# zou-zhongyuan.github.io
Personal software engineering blog and portfolio

<p align="center">
  <a href="https://zou-zhongyuan.github.io/#showreel">
    <picture>
      <source media="(prefers-reduced-motion: reduce)" srcset="./media/showreel.webp">
      <img src="./media/preview.webp" alt="作品档案 · 23-second project film. Select to play with sound." width="800">
    </picture>
  </a>
  <br>
  <a href="https://zou-zhongyuan.github.io/#showreel"><strong>▶ Watch 作品档案 · 00:23</strong></a> &nbsp;·&nbsp; <a href="https://zou-zhongyuan.github.io/media/showreel.mp4?v=archive23">MP4 · 1080p</a>
</p>

The homepage contains interactive experiments and a filterable project gallery. The [archive](projects.html) supports text search. Both pages work directly from the repository without a build step.

Run `python3 tests/check_site.py -v` before publishing to check local links, accessible control references, project categories and public repository links. The tests do not contact external sites.

## Research and prototypes

[RankLab](labs/ranklab/README.md) · [AgentMemoryLab](labs/agentmemorylab/README.md) · [ForgePilot](labs/forgepilot/README.md) · [ToolForge](labs/toolforge/README.md) · [软件工程智能体综述](labs/agent-review/README.md) · [技术与岗位调研](labs/career-research/README.md)

## Software verification studies

- **[Campus Checkout](labs/checkout/)** compares committed histories, replays the shortest witnesses for eight injected faults and shows a controlled SQLite experiment. See the [pinned simulator revision and synchronization procedure](labs/checkout/README.md).
- **[Boundary Atlas](labs/boundary/)** compares input selection and assertion strength for a 50-item export policy. The [reproduction guide](labs/boundary/README.md) includes a general minimum-set proof, alternate domain sizes and a fault that escapes the four-point suite.

The studies are static. Open either lab's `index.html` directly or use GitHub Pages. All charts use checked-in data and both work offline. The experiments and explanatory text were developed with Codex assistance.

```sh
python3 -B -m unittest discover -s labs/boundary -v
python3 -B labs/boundary/experiment.py --check
python3 labs/bundle.py --check
```

To refresh the boundary bundle, run `python3 labs/bundle.py` after regenerating `labs/boundary/results.json`. The browser checks require Chrome and Node.js 20+ only during testing. Run `npm ci --prefix tests --ignore-scripts` followed by `node tests/labs.cjs`.
