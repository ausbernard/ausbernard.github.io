# ausbernard.github.io

Personal site. Plain HTML + CSS, no build step. Posts live in `writing/`, and each new post is also listed in `writing/index.html` (with a topic) and in the three most recent posts on `index.html`.

## Before any `git push`: sensitive content review

This repo is public, and the site includes writing about learning security and networking. Before pushing, review every added or changed line in the commits being pushed (`git diff origin/main...HEAD`), especially in `writing/`. **Do not push** if any of the following appear. Tell the author what you found and where, and wait.

- **Employer details.** Posts never name the employer or describe its internal systems, tooling, incidents, customers or teams. The existing role line on the home page is the only exception.
- **Network details that point at real machines.** Public IP addresses, Wi-Fi network names, router models, devices on the home LAN, MAC addresses, VPN details. Private lab ranges (for example `192.168.64.x`) are fine.
- **Identifying terminal output.** Real usernames or hostnames in prompts, and full `ss`/`nmap`/service output showing exact software versions from anything other than a throwaway lab VM.
- **Secrets.** Keys, tokens, passwords, `.env` contents, including inside code samples.
- **Personal details.** Appointments, travel plans, home location, personal email or phone.
- **Images.** Check any new file in `assets/` for the same things.

Also check for the terms listed in `.githooks/private-terms.txt` (gitignored, local only). Never copy those terms into a tracked file, a commit message or a PR description, including this one.

The `.githooks/pre-push` hook catches the pattern-based cases and blocks the push, but it can't judge context, so this review still applies. Never bypass it with `--no-verify` unless the author approves that specific finding.

After changing the hook, run its tests: `python3 .githooks/test_pre_push.py`. Fake secrets in the tests are built at runtime, so keep it that way.

## Before any `git push`: security advisory check

Before pushing, search the web for recent security advisories, patches or vulnerabilities that could affect this setup:

- Git itself, especially anything involving hooks, `core.hooksPath`, or `git push`
- Python 3 (the hook uses `subprocess`, `re` and `ipaddress`)
- GitHub Pages, and GitHub Actions if a workflow has been added
- Any third-party scripts, fonts or embeds the site loads

Compare what you find with the versions in use (`git --version`, `python3 --version`). Then report back with what's relevant, what isn't, and what you'd change. **Don't change any code or push until the author has decided what to do.** If nothing relevant turned up, say so in one line and carry on.

Searches must stay generic: name only the software and versions, never anything from this repo's content, the author, or `.githooks/private-terms.txt`.

Setup in a fresh clone: `git config core.hooksPath .githooks`, then recreate `.githooks/private-terms.txt` (one term per line).
