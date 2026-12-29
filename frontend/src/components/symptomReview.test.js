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
    expect(host.querySelector('dialog ul[aria-label="Selected symptoms"] li').textContent).toBe('Fever');
  }
});

test('region filters never select items and the same selection survives both views', () => {
  act(() => root.render(<SymptomAnalysis />));
  click(button('Body map'));
  click(button('Chest'));
  expect(review().disabled).toBe(true);
  expect(button('Fever')).toBeUndefined();
  click(button('Chest Pain'));
  expect(host.querySelector('[role=alert]')).toBeTruthy();
  click(button('Head'));
  expect(button('Chest Pain')).toBeUndefined();
  click(button('Headache'));
  click(button('Cards'));
  expect(button('Chest Pain').getAttribute('aria-pressed')).toBe('true');
  click(review());
  expect([...host.querySelectorAll('dialog ul[aria-label="Selected symptoms"] li')].map(el => el.textContent)).toEqual(['Chest Pain', 'Headache']);
  click(button('Edit selection'));
  click(button('Clear All'));
  expect(host.querySelector('[role=alert]')).toBeNull();
  click(button('Undo removal'));
  expect(host.querySelector('[role=alert]')).toBeTruthy();
});

test('region search and reset preserve the selected symptoms', () => {
  open();
  click(button('Edit selection'));
  click(button('Body map'));
  click(button('General'));
  click(host.querySelector('input[type=checkbox]'));
  expect(host.querySelectorAll('.grid button')).toHaveLength(1);
  click(button('Head'));
  expect(host.querySelectorAll('.grid button')).toHaveLength(0);
  click(button('Reset filters'));
  expect(host.querySelectorAll('.grid button')).toHaveLength(25);
  expect(button('Fever').getAttribute('aria-pressed')).toBe('true');
});

test('switching themes retains the current selection and remembers the preference', () => {
  const { ThemeProvider } = require('../context/ThemeContext');
  const App = require('../App').default;
  localStorage.setItem('mediassist-theme', 'light');
  act(() => root.render(<ThemeProvider><App /></ThemeProvider>));
  click(button('Fatigue'));
  click(button('Dark mode'));
  expect(document.documentElement.classList.contains('dark')).toBe(true);
  expect(localStorage.getItem('mediassist-theme')).toBe('dark');
  expect(button('Fatigue').getAttribute('aria-pressed')).toBe('true');
  click(button('Light mode'));
  expect(localStorage.getItem('mediassist-theme')).toBe('light');
  localStorage.clear();
});
