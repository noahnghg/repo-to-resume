# repo-to-resume

A Claude skill that turns a codebase into resume bullets you can defend in an interview.

It scans your repo for evidence, asks up to four questions about what code can't show, then writes 3-4 bullets for your target role (backend, AI/ML infrastructure, full-stack, quant dev, or new grad) in two versions:

- **Safe/Verified:** backed only by your repo and your answers. Paste it as is.
- **Impact-Optimized:** has `[placeholders]` for numbers worth measuring, with a quick way to get each one.

## Install

**With the skills CLI**, for Claude Code and other agents:

```bash
npx skills add noahnghg/repo-to-resume
```

**As a Claude Code plugin**, from inside a session:

```
/plugin marketplace add noahnghg/repo-to-resume
/plugin install repo-to-resume@noahnghg
```

You need Python 3.8 or later. Git is optional and adds commit history.

## Use

Open your project and ask:

```
Turn this repo into resume bullets for backend roles.
```

```
Write portfolio highlights for https://github.com/me/my-project
```

```
How should I describe ~/code/chat-app on my resume? I'm a new grad.
```

You can also call it by name: `/repo-to-resume` when installed with the skills CLI, or `/repo-to-resume:repo-to-resume` as a plugin.

## How it works

1. **Scan:** a read-only script collects languages, dependencies, Docker and CI setup, tests, layout, and git activity.
2. **Grill me:** Claude asks 3-4 questions about motivation, metrics, trade-offs, and target role.
3. **Write:** Claude drafts both versions of each bullet from the [rubric](skills/repo-to-resume/references/rubric.md).
4. **Check:** Claude flags weak verbs, missing keywords, and bullets over 220 characters.

The rubric draws on recruiter advice, university career guides, and patterns in resumes people shared after passing big tech and quant screens. Its [sources](skills/repo-to-resume/references/rubric.md#sources) are listed with their limits.

The scanner makes no network requests, and also runs on its own:

```bash
python3 skills/repo-to-resume/scripts/scan_repo.py path/to/repo
python3 skills/repo-to-resume/scripts/scan_repo.py path/to/repo --format json
```

## Layout

```
repo-to-resume/
├── .claude-plugin/
│   ├── marketplace.json
│   └── plugin.json
├── skills/
│   └── repo-to-resume/
│       ├── SKILL.md
│       ├── references/
│       │   └── rubric.md
│       └── scripts/
│           └── scan_repo.py
├── LICENSE
└── README.md
```

## Develop

```bash
claude plugin validate . --strict
claude --plugin-dir .
```

## License

[MIT](LICENSE)
