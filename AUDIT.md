# Performance and reliability review — 0.16.13

This review examined editing and recursive components, rendering, spelling,
navigation/includes, search, builds, and resource shutdown. Changes address
specific reproduced or fault-injected problems; this is not a guarantee against
all possible crashes or operating-system resource exhaustion.

## Repeated work and duplicated logic

- Navigation previously scanned every document's references for every labeled
  target. It now builds a label-to-references index once per refresh. Source line
  starts and line previews are shared rather than counted or sliced repeatedly.
- Each GUI render poll previously traversed the recursive editor sessions seven
  times. It now takes one snapshot and reuses it. Image handles are recorded
  when assigned instead of repeatedly queried from every Tk label. Reference
  controls are updated only when their enabled state changes.
- Font changes and zoom previously maintained separate copies of font, tab,
  gutter and geometry updates. They now share one implementation.
- Spelling previously scanned the entire URL/code exclusion list for each word.
  Exclusions are now merged once and located with binary searches.
- Waiting for reference-layout readiness now uses a short timer instead of
  repeatedly rescheduling an idle callback without a delay.

## Memory

- Disk document caching now retains at most 256 recent files. Live open buffers
  replace the corresponding cached disk copy.
- The renderer cache is limited by both entry count and PNG bytes (128 entries,
  64 MiB), retaining one oversized newest completion long enough for the GUI to
  consume it. Images currently required for display remain available separately.
- The application streams build output without also accumulating another
  complete copy in the output-reader worker. The full displayed log is retained.
- Undo history and document source are preserved; this update introduces no
  truncation of user edits or build logs.

## Failure paths addressed

- A dead render worker previously could raise during the next submission and
  stop GUI polling. A replacement worker is now created for subsequent requests;
  failed equations report errors in their placeholders.
- Explicit Refresh now advances a render generation. An older in-flight result
  cannot overwrite the refreshed result, including when the request key is the
  same because an imported dependency changed on disk.
- Applying an equation previously relied solely on the renderer's bounded
  cache. It now also accepts its already-rendered visible result after eviction.
- Corrupt, missing or excessively large preview image data is reported locally
  instead of allowing image-decoding exceptions to stop the GUI polling loop.
- Build-reader exceptions now produce a failed-build message and reset the
  runner, rather than escaping the poll loop.
- Late spelling callbacks stop after their overlay is closed. Pending spelling
  work is cancelled before shutting down the service. Renderer, spelling-service,
  build-runner and application shutdown are safe to invoke repeatedly.
- Search escape decoding rejects surrogate code points before they can reach Tk.

## Validation

- Full suite: **324 passed**.
- A subsequent 36-test navigation/include/build/failure selection passed after
  the final small navigation-cache refinements.
- Added fault injection covers worker death and submission failure, failure to
  recreate a worker, stale completions, cache-byte pressure, build-reader errors,
  invalid Unicode, corrupt PNGs, evicted active previews and late callbacks.
- The executable archive was tested with a real worker process deliberately
  terminated by `os._exit`. Refresh successfully rendered its equation afterward;
  a subsequent build streamed output and repeated shutdown completed normally.
- Local synthetic spelling extraction benchmark: 1,800 URLs and 3,600 prose
  words, median of four runs, approximately **686 ms before / 8 ms after**.
  This measures the exclusion/word-extraction path, not overall typing speed.
