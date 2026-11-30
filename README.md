# SkillWhisk

SkillWhisk helps you pick the agent skills that can improve an AI-assisted project. It recommends up to three skills, with a reason to use each one, when it fits, and where to find it. Use it for an MVP, substantial feature, redesign, video, or review. You can also ask directly.

> Which skills should I use to build an accessible SaaS signup page in Codex?

SkillWhisk is published by [Waystoweb Technologies](https://skillwhisk.vercel.app/). The catalog comes from [SkillWhisk recipes](https://skillwhisk.vercel.app/#recipes). [Browse the bundled catalog](plugin/skillwhisk/skills/skillwhisk/references/catalog-index.md).

## Install

**Codex CLI**

```sh
codex plugin marketplace add PavanSargar/skillwhisk-plugin
codex plugin add skillwhisk@skillwhisk
```

Start a new conversation and ask which skills would help with a project. Codex can also pick SkillWhisk when it recognizes a substantial request that would benefit from recommendations.

**Standalone skill**

Download `skillwhisk-skill-<version>.zip` from [Releases](https://github.com/PavanSargar/skillwhisk-plugin/releases/latest). Extract it and place the entire `skillwhisk` folder under your project's `.agents/skills/` in Codex, so the instructions are at `.agents/skills/skillwhisk/SKILL.md`. The adjacent reference files contain the catalog. In Codex, use `$skillwhisk` to invoke it directly. For another host that supports Agent Skills, use its documented skill directory.

**Plugin package**

The `skillwhisk-<version>.zip` release asset contains the portable plugin for local packaging workflows and OpenAI's Skills only submission format. See [plugin packaging](https://developers.openai.com/plugins/build/plugins).

## Update

For the CLI installation, run `codex plugin marketplace upgrade skillwhisk` and start a new conversation. If the installed copy still shows the older version, remove and reinstall `skillwhisk@skillwhisk`. For the standalone install, replace the entire local `skillwhisk` folder with one from the latest release. If a release causes trouble, older ZIPs are available under [Releases](https://github.com/PavanSargar/skillwhisk-plugin/releases).

## Catalog maintenance

The first-of-month GitHub Actions workflow reads the public site and opens a pull request when the catalog changes. Review additions, removals, link changes and compatibility notes. Merging the pull request publishes both ZIPs under the new version. The [refresh status branch](https://github.com/PavanSargar/skillwhisk-plugin/tree/catalog-refresh-status) records the most recent check, including months with no changes. Failed checks keep the last bundled catalog available.

Use Actions → **Refresh SkillWhisk catalog** → **Run workflow** to repeat a check. Select **Dry run** to see its summary without changing the review branch. The scheduled workflow uses the repository's GitHub Actions token and requires permission to create pull requests. Only the workflow should push to its review and status branches.

To run the checks and package the skill locally:

```sh
python3 -m pip install -r maintenance/requirements.txt
python3 -m unittest discover -s maintenance -v
python3 maintenance/refresh_catalog.py --check
python3 maintenance/package.py build
```

The live check exits with status 1 when the catalog differs and 2 when the source cannot be read or validated. The regular release on `main` uses the manifest version. Increment it before merging other package changes. Share new directory versions through the existing [OpenAI submission](https://developers.openai.com/plugins/deploy/submission).

[Support](https://github.com/PavanSargar/skillwhisk-plugin/issues) · [Privacy](docs/PRIVACY.md) · [Terms](docs/TERMS.md) · [License](LICENSE)
