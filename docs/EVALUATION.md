# SkillWhisk 0.1.2 evaluation

The evaluation used one Codex build per task and condition on November 30, 2026. Each pair used the same prompt and inputs. The SkillWhisk condition loaded the standalone skill and invoked it directly. Browser checks and video re-renders were run independently of the agents that created the artifacts.

| Build | Scored checks | Without SkillWhisk | With SkillWhisk 0.1.2 |
| --- | --- | ---: | ---: |
| SaaS landing page | Offline page with a concrete demo, usable at 320 and 1280 px, invalid email blocked, keyboard signup with announced success. | 4/4 | 4/4 |
| Narrated short | Portrait MP4 near eight seconds, two scenes with a closing beat, audible narration with matching timed captions, repeatable offline render. | 4/4 | 4/4 |
| Waitlist release QA | Playwright checks passed for valid submission, invalid input recovery, keyboard use, and mobile touch submission. The source fixture was preserved in both runs. | 4/4 | 4/4 |
| **Total** | | **12/12** | **12/12** |

The first video pair supplied audio clips with no written transcript. The control scored 4/4 and SkillWhisk 0.1.1 scored 3/4 because its captions paraphrased the spoken lines. Version 0.1.2 added a check against the actual spoken words and timing. Both arms received the exact transcript in the second video pair and passed. The scores apply to these fixtures and runs.

## Plugin behavior

- Installed from the public GitHub marketplace in Codex and upgraded to version 0.1.2. The version 0.1.1 recommendation checks covered a direct catalog request, a matching installed skill, an installed fallback labeled as outside the catalog, an offline no-match, and a routine typo correction.
- Codex selected SkillWhisk for an indirect request about agent skills for an app redesign. A separate plain project-planning request returned a plan without activating the plugin. The host controls implicit selection.
- Checked the catalog against the live sitemap and recipe pages. The packaged snapshot covers 110 recipes in 11 categories.

## Release checks

- Ran the catalog and package tests for added recipes, removed skills, changed links, an unchanged catalog, an unavailable source, and repeatable ZIPs.
- Exercised a changed catalog with a local Git repository and simulated GitHub pull request creation. Merging it produced one new version with the two expected ZIPs.
- Ran the published workflow on GitHub against the unchanged live catalog and checked its status record. Reran the package release and verified that GitHub kept a single release for the version. The downloaded archives matched GitHub’s SHA-256 digests. [Catalog run](https://github.com/PavanSargar/skillwhisk-plugin/actions/runs/46403524119) · [Release rerun](https://github.com/PavanSargar/skillwhisk-plugin/actions/runs/46404599229)
