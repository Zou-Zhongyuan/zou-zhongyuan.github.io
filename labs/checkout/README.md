# Campus Checkout · Interactive companion

[Launch the study](https://zou-zhongyuan.github.io/labs/checkout/) · [Source revision](https://github.com/Zou-Zhongyuan/campus-checkout-workflow/tree/693bf885ada1f1df220c7d4f4e79a8c1d5d6d0c9) · [Minimum-set proof](https://github.com/Zou-Zhongyuan/campus-checkout-workflow/blob/693bf885ada1f1df220c7d4f4e79a8c1d5d6d0c9/OBSERVABILITY.md)

The page renders a fixed snapshot of three experiments. The first panel computes the exact number of history pairs separated by any selected subset of the 18 callbacks. Each probe starts from an independent copy of a history. The second and third panels display measured counterexamples, race outcomes and process-exit records.

To check the snapshot from the root of this site, use Python 3.10+ and a checkout of the simulator at the linked revision.

```sh
git clone https://github.com/Zou-Zhongyuan/campus-checkout-workflow.git ../campus-replication
git -C ../campus-replication checkout --detach 693bf885ada1f1df220c7d4f4e79a8c1d5d6d0c9
python3 labs/bundle.py --checkout ../campus-replication --check
```

The exporter reads only `results/histories.json`, `results/verification.json` and `results/durable.json` in that checkout, plus the local Boundary Atlas results. Omit `--check` to refresh both bundles after reviewing an intentional data change. Update the pinned revision here and in CI at the same time. For a fresh run of the simulator experiments follow the [replication steps](https://github.com/Zou-Zhongyuan/campus-checkout-workflow/blob/693bf885ada1f1df220c7d4f4e79a8c1d5d6d0c9/README.md#reproduce).
