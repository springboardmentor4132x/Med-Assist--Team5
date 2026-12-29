import React, { useEffect, useRef, useState } from 'react';
import ProgressIndicator from './ProgressIndicator';
import { X } from 'lucide-react';

export default function ConfirmationModal({ symptoms, onClose, onSubmit }) {
  const dialog = useRef(null);
  const pending = useRef(false);
  const [status, setStatus] = useState('review');
  const busy = status === 'sending';
  const sent = status === 'sent';
  const connected = typeof onSubmit === 'function';

  useEffect(() => {
    const element = dialog.current;
    const trigger = document.activeElement;
    element.showModal();
    return () => {
      element.close();
      trigger?.focus();
    };
  }, []);

  async function submit() {
    if (!connected || pending.current || sent || !symptoms.length) return;
    pending.current = true;
    setStatus('sending');
    try {
      const result = await onSubmit(symptoms.map(s => s.name.trim().toLowerCase()));
      setStatus(result?.ok === true ? 'sent' : 'error');
    } catch {
      setStatus('error');
    } finally {
      pending.current = false;
    }
  }

  return (
    <dialog
      ref={dialog}
      aria-labelledby="review-title"
      aria-describedby="review-message"
      onCancel={event => {
        event.preventDefault();
        if (!pending.current) onClose();
      }}
      className="m-auto w-11/12 max-w-md max-h-[85vh] overflow-y-auto rounded-2xl border p-5 sm:p-7 shadow-2xl backdrop:bg-black/50"
      style={{ backgroundColor: 'rgb(var(--card))', color: 'rgb(var(--text))', borderColor: 'rgb(var(--border))' }}
    >
      <ProgressIndicator reviewing />
      <div className="flex items-center justify-between gap-3">
        <h2 id="review-title" className="text-lg font-bold">
          {sent ? 'Symptoms submitted' : 'Review your symptoms'}
        </h2>
        <button type="button" aria-label="Close" disabled={busy} onClick={onClose}
          className="p-3 rounded-lg disabled:opacity-40">
          <X size={18} aria-hidden="true" />
        </button>
      </div>
      <p id="review-message" role="status" className="text-base my-3">
        {!connected ? 'Preview only. Nothing has been sent or saved.'
          : sent ? 'Submission confirmed.'
          : busy ? 'Submitting…' : 'Check your selection before submitting.'}
      </p>
      <ul className="flex flex-wrap gap-2 my-4" aria-label="Selected symptoms">
        {symptoms.map(s => (
          <li key={s.id} className="text-base rounded-xl px-3 py-2"
            style={{ backgroundColor: 'rgb(var(--sel-bg))' }}>{s.name}</li>
        ))}
      </ul>
      {status === 'error' && (
        <p className="mb-4 text-base" role="alert">
          Submission was not confirmed. Your selection is still here. Check before retrying.
        </p>
      )}
      <div className="flex flex-col sm:flex-row gap-2">
        <button type="button" disabled={busy} onClick={onClose}
          className="flex-1 rounded-xl border p-3 text-base font-semibold disabled:opacity-50">
          {sent ? 'Done' : 'Edit selection'}
        </button>
        {connected && !sent && (
          <button type="button" disabled={busy || !symptoms.length} onClick={submit}
            className="primary flex-1">
            {busy ? 'Submitting…' : status === 'error' ? 'Retry' : 'Confirm and submit'}
          </button>
        )}
      </div>
    </dialog>
  );
}
