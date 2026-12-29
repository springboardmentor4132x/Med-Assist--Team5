# Module 2 — Symptom selection

The standalone React frontend lets users search 25 symptoms, select multiple items and review their choices. Selections stay in component state and disappear on reload. The standalone app does not send or save a patient record.

## Run locally

From the repository root, run the following commands with Node.js and npm installed.

```bash
cd frontend
npm ci
npm start
```

## Components and behavior

- `src/data/symptomsData.js` supplies stable IDs, names, icons, categories and warning flags.
- `src/components/symptomSearch.js` normalizes whitespace and case. It prioritizes names and aliases. If there are no direct matches, queries of four or more characters can suggest a term one insertion, deletion or substitution away. Suggestions require manual selection.
- `SymptomAnalysis.jsx` keeps the selected items independent of the search filters. Undo restores the most recent removal or clear operation until the next selection change.
- `ConfirmationModal.jsx` opens a native dialog. Edit or Escape returns to the selection. The standalone view displays a preview and has no network action.

## Future integration

The parent may pass an asynchronous `onSubmit(names)` prop to `SymptomAnalysis`. It receives an array of normalized catalogue names such as `["fever", "cough"]` only after confirmation. The parent owns authentication, patient fields, request timeouts and preventing duplicate records across retries. Resolve with `{ ok: true }` only after the server confirms success. Other results and rejected promises preserve the selection and offer a retry. The component disables repeat confirmation while the request is pending.

## Verification

From the frontend directory run `CI=true npx react-scripts test --watchAll=false --runInBand` and `npm run build`. The component tests stub native dialog methods. Check keyboard focus, scrolling and narrow screens in a browser.

## Demo checklist

1. Search for “fevr” and select Fever. Clear search, enter “tiredness” and select Fatigue.
2. Enable Selected only. Clear all, then undo. Both items should return.
3. Open Review. Check both names and the preview notice. Press Escape and verify the selection remains.
4. At 375 px width, verify the last card is reachable and the review actions fit in both themes.
