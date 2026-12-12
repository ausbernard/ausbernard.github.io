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

Setup in a fresh clone: `git config core.hooksPath .githooks`, then recreate `.githooks/private-terms.txt` (one term per line).
