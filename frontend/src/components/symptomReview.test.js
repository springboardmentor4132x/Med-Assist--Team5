import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import SymptomAnalysis from './SymptomAnalysis';

let host, root;
const button = label => [...host.querySelectorAll('button')].find(b => b.textContent.trim() === label);
const review = () => host.querySelector('[aria-haspopup="dialog"]');
const click = el => act(() => { el.click(); });

beforeEach(() => {
  global.IS_REACT_ACT_ENVIRONMENT = true;
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  // jsdom lacks native dialog behavior. Only stub the lifecycle methods.
  jest.spyOn(document, 'createElement').mockImplementation((name, ...args) => {
    const el = Document.prototype.createElement.call(document, name, ...args);
    if (name === 'dialog') {
      el.showModal = () => el.setAttribute('open', '');
      el.close = () => el.removeAttribute('open');
    }
    return el;
  });
});

afterEach(() => {
  act(() => root.unmount());
  jest.restoreAllMocks();
  host.remove();
  delete global.IS_REACT_ACT_ENVIRONMENT;
});

function open(onSubmit) {
  act(() => root.render(<SymptomAnalysis onSubmit={onSubmit} />));
  expect(review().disabled).toBe(true);
  click(button('Fever'));
  review().focus();
  click(review());
}

test('standalone review never claims success and editing retains selections', () => {
  open();
  const dialog = host.querySelector('dialog[open]');
  expect(dialog.textContent).toContain('Preview only');
  expect(dialog.textContent).toContain('Fever');
  expect(button('Confirm and submit')).toBeUndefined();
  click(button('Edit selection'));
  expect(button('Fever').getAttribute('aria-pressed')).toBe('true');
  expect(document.activeElement).toBe(review());
});

test('cancel returns to the form', () => {
  open();
  act(() => { host.querySelector('dialog').dispatchEvent(new Event('cancel', { cancelable: true })); });
  expect(host.querySelector('dialog')).toBeNull();
});

test('explicit confirmation sends once and waits for acknowledgement', async () => {
  let finish;
  const send = jest.fn(() => new Promise(resolve => { finish = resolve; }));
  open(send);
  expect(send).not.toHaveBeenCalled();
  const confirm = button('Confirm and submit');
  click(confirm);
  click(confirm);
  expect(send).toHaveBeenCalledTimes(1);
  expect(send).toHaveBeenCalledWith(['fever']);
  expect(confirm.disabled).toBe(true);
  await act(async () => { finish({ ok: true }); });
  expect(host.querySelector('dialog').textContent).toContain('Submission confirmed');
});

test('missing acknowledgement and network failure keep selections for retry', async () => {
  const send = jest.fn().mockResolvedValueOnce({}).mockRejectedValueOnce(new Error('offline'));
  open(send);
  for (const label of ['Confirm and submit', 'Retry']) {
    await act(async () => { button(label).click(); });
    expect(host.querySelector('dialog [role=alert]')).toBeTruthy();
    expect(host.querySelector('dialog li').textContent).toBe('Fever');
  }
});
