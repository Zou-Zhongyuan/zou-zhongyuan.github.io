# Campus Checkout · Interactive companion

[Launch the study](https://zou-zhongyuan.github.io/labs/checkout/) · [Source revision](https://github.com/Zou-Zhongyuan/campus-checkout-workflow/tree/685b1a4ffa55bc9e4db35869daa837a318949781) · [Minimum-set proof](https://github.com/Zou-Zhongyuan/campus-checkout-workflow/blob/685b1a4ffa55bc9e4db35869daa837a318949781/OBSERVABILITY.md)

<p align="center">
  <a href="https://zou-zhongyuan.github.io/watch/campus-checkout/">
    <picture>
      <source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/Zou-Zhongyuan/campus-checkout-workflow/main/docs/film/poster.jpg">
      <img src="https://raw.githubusercontent.com/Zou-Zhongyuan/campus-checkout-workflow/main/docs/film/preview.webp" alt="Campus Checkout · 24-second project film. Select to play with sound." width="800">
    </picture>
  </a>
  <br>
  <a href="https://zou-zhongyuan.github.io/watch/campus-checkout/"><strong>▶ Watch Campus Checkout · 00:24</strong></a> &nbsp;·&nbsp; <a href="https://raw.githubusercontent.com/Zou-Zhongyuan/campus-checkout-workflow/main/docs/film/campus-checkout.mp4">MP4 · 1080p</a>
</p>

The page compares [six library profiles](https://github.com/Zou-Zhongyuan/campus-checkout-workflow/tree/main/external) and [two public collections](https://github.com/Zou-Zhongyuan/campus-checkout-workflow/tree/main/evidence) alongside three simulator experiments. The first panel computes the exact number of history pairs separated by any selected subset of the 18 callbacks. Each probe starts from an independent copy of a history. Separate panels display measured counterexamples, race outcomes and process-exit records.

To check the snapshot from the root of this site, use Python 3.10+ and a checkout of the simulator at the linked revision.

```sh
git clone https://github.com/Zou-Zhongyuan/campus-checkout-workflow.git ../campus-replication
git -C ../campus-replication checkout --detach 685b1a4ffa55bc9e4db35869daa837a318949781
python3 labs/bundle.py --checkout ../campus-replication --check
python3 labs/checkout/sync.py --checkout ../campus-replication --check
```

The research exporter reads the history graph, external profiles and summaries from evidence, payments and retry. The simulator exporter reads `results/histories.json`, `results/verification.json` and `results/durable.json` in that checkout, plus the local Boundary Atlas results. Omit `--check` to refresh the bundles after reviewing an intentional data change. Update the pinned revision here and in CI at the same time. For a fresh run of the simulator experiments follow the [replication steps](https://github.com/Zou-Zhongyuan/campus-checkout-workflow/blob/685b1a4ffa55bc9e4db35869daa837a318949781/README.md#reproduce).
