# SSH Captcha (libpam-captcha-hardened 1.0.3): Installation Guide

Nov 9, 2026 · @Pravin Pawar

## Overview

The package puts a typed-word captcha in front of SSH password logins on Ubuntu 22.04 and 24.04; public key logins are not affected. Installing it changes nothing. Running `pam-captcha-setup enable` changes exactly two files and keeps a backup of both.

A user logging in with a password sees a random word drawn in ASCII art and must type it before the password prompt appears. A wrong word ends the attempt without reaching the password check.

```text
Observe the picture below and answer the question listed afterwards:
    _______    _________       ____  _______
   / ____/ |  / /_  __/ |     / /  |/  / __ \
  / /_   | | / / / /  | | /| / / /|_/ / /_/ /
 / __/   | |/ / / /   | |/ |/ / /  / / _, _/
/_/      |___/ /_/    |__/|__/_/  /_/_/ |_|
Type the text above: fvtwmr
Password:
```

Each challenge uses one of the fonts `big`, `slant` or `banner` at random; the answer is not case-sensitive. With `--font bubble` ([Step 3](#step-3-enable-the-captcha)) the challenge looks like this instead, and the answer must match the case exactly:

```text
Observe the picture below and answer the question listed afterwards:
  _   _   _   _   _   _   _   _
 / \ / \ / \ / \ / \ / \ / \ / \
( O | s | t | K | T | Z | n | y )
 \_/ \_/ \_/ \_/ \_/ \_/ \_/ \_/
Type the text above (case sensitive): OstKTZny
```

## Before you start

Use the `.deb` built for the server's release; the other one will not install (apt refuses it on a libc dependency). Check the release with `lsb_release -rs`.

| Release | Package | Module path | Tested with |
|---|---|---|---|
| Ubuntu 24.04 | `libpam-captcha-hardened_1.0.3+ubuntu24.04_amd64.deb` | `/usr/lib/x86_64-linux-gnu/security/pam_captcha.so` | OpenSSH 9.6p1, PAM 1.5.3 |
| Ubuntu 22.04 | `libpam-captcha-hardened_1.0.3+ubuntu22.04_amd64.deb` | `/lib/x86_64-linux-gnu/security/pam_captcha.so` | OpenSSH 8.9p1, PAM 1.4.0 |

| Action | What changes on the server | Undo |
|---|---|---|
| `apt install ./libpam-captcha-hardened_*.deb` | Adds the PAM module, the `pam-captcha-setup` command, man pages and docs. Installs `figlet` if missing. No configuration is touched. | `apt remove libpam-captcha-hardened` |
| `pam-captcha-setup enable` | Writes `/etc/ssh/sshd_config.d/10-pam-captcha.conf`, reloads ssh, then adds one captcha line (plus a marker comment) to `/etc/pam.d/sshd`. Backup in `/var/backups/pam-captcha/`. | `pam-captcha-setup disable` |
| `pam-captcha-setup disable` | Removes the PAM line, deletes the drop-in, reloads ssh. `/etc/pam.d/sshd` is restored byte for byte. | `pam-captcha-setup enable` |
| `apt remove` (or removing `figlet`) | Runs `disable` first if the captcha is on, then removes the package files. | Reinstall, then `enable` |

Requirements and precautions:

- Root or sudo on the server, and `openssh-server` installed.
- `/etc/ssh/sshd_config` must contain `Include /etc/ssh/sshd_config.d/*.conf` (Ubuntu default). `enable` stops if it is missing.

> [!IMPORTANT]
> Keep one root SSH session open from start to finish. If anything goes wrong, you fix or roll back from that session.

> [!WARNING]
> **Cluster nodes:** node-to-node SSH, Slurm prolog/epilog, pdsh, Ansible and BCM cannot answer a captcha. They normally use keys, which are never asked. Plan which internal networks to pass with `--exempt` ([Step 3](#step-3-enable-the-captcha)).

> [!CAUTION]
> If BCM, Ansible or another tool manages `/etc/pam.d/sshd` or `sshd_config`, it may undo the change on its next sync. Add the change to that tool's image or template as well.

Roll out on one or two non-critical nodes first, then the rest of the fleet.

## Step 1: Copy the package and verify it

Copy the `.deb` and `SHA256SUMS` to the server and check the checksum before installing. This step changes nothing on the server.

```bash
# from your workstation
scp libpam-captcha-hardened_1.0.3+ubuntu24.04_amd64.deb SHA256SUMS admin@node01:/tmp/

# on the server
cd /tmp
sha256sum -c SHA256SUMS --ignore-missing
```

Expected output:

```text
libpam-captcha-hardened_1.0.3+ubuntu24.04_amd64.deb: OK
```

Any other result means the file is damaged or not the one released; copy it again.

| File | SHA-256 |
|---|---|
| `libpam-captcha-hardened_1.0.3+ubuntu24.04_amd64.deb` | `0ab78def532ffb20a9c6b23a2979ea93b474607576080ed5663f0f9f05600113` |
| `libpam-captcha-hardened_1.0.3+ubuntu22.04_amd64.deb` | `c8b5c9e7daccfcaa7d361c5fe5556e02b0a8aad2601052096550013bdb348dda` |

## Step 2: Install the package

Installing adds files only; SSH keeps working exactly as before until Step 3.

```bash
sudo apt install ./libpam-captcha-hardened_1.0.3+ubuntu24.04_amd64.deb
```

> [!TIP]
> Use `apt install ./file.deb`, not `dpkg -i`, so `figlet` is pulled in automatically.

The install ends with:

```text
libpam-captcha-hardened installed. Nothing is enabled yet.
To turn the SSH captcha on: pam-captcha-setup enable [--exempt 10.0.0.0/8]
To check: pam-captcha-setup status
```

Files added by the package:

| Path | What it is |
|---|---|
| `/usr/lib/x86_64-linux-gnu/security/pam_captcha.so` (24.04) or `/lib/x86_64-linux-gnu/security/pam_captcha.so` (22.04) | The PAM module that shows the captcha |
| `/usr/sbin/pam-captcha-setup` | Helper to enable, disable and check the captcha |
| `/usr/share/man/man8/pam-captcha-setup.8.gz`, `/usr/share/man/man8/pam_captcha.8.gz` | Man pages |
| `/usr/share/doc/libpam-captcha-hardened/` | README, changelog, copyright |
| `/usr/bin/figlet` and fonts in `/usr/share/figlet/` | From the `figlet` package, if it was not already installed |

Not changed by the install: `/etc/pam.d/sshd`, anything under `/etc/ssh/`, running sshd, users, keys, firewall. Confirm with:

```bash
sudo pam-captcha-setup status
```

```text
module: /usr/lib/x86_64-linux-gnu/security/pam_captcha.so
figlet: /usr/bin/figlet
PAM: not enabled
sshd conf: not present
```

## Step 3: Enable the captcha

One command turns the captcha on; it edits two files, reloads ssh, and restores the backup on any failure.

```bash
# internet-facing host
sudo pam-captcha-setup enable

# cluster node: internal network may use keys only (no captcha, no password)
sudo pam-captcha-setup enable --exempt 10.0.0.0/8
```

| Option | Effect |
|---|---|
| `--exempt CIDR` | Clients from this network may log in with public keys only: no captcha and no password. Repeat for several networks. IPv4 and IPv6 accepted; leading zeros are rejected because sshd reads `010.0.0.0/8` as octal (`8.0.0.0/8`). |
| `--len N` | Word length 4 to 12, default 6 (8 with `--font bubble`). Long words are split into two rows so they fit an 80-column terminal. |
| `--font LIST` | figlet fonts to pick from at random, comma-separated, default `big,slant,banner`. Any installed font in `/usr/share/figlet/` except `term`, `mnemonic`, `digital` and `ivrit`. `bubble` gives the joined look `( O \| s \| t )` with mixed-case letters and a case-sensitive answer; it shows the letters as plain text, so it stops scanners but not a script written for your server, and `enable` prints a warning. |
| `--math` | Mix arithmetic challenges (for example `47 * 23`) with word challenges. |
| `--no-reload` | Write the files without reloading ssh. Until you run `systemctl reload ssh`, clients using the plain password method fail to log in. |

### What `enable` does, in order

1. Checks prerequisites: figlet, the module, `/etc/pam.d/sshd` (must not be a symlink), the `Include` line, an auth section in PAM, and that the current sshd config passes `sshd -t`. Nothing is changed if any check fails.
2. Copies `/etc/pam.d/sshd` (and the drop-in, if present) to `/var/backups/pam-captcha/<date>-<time>-<pid>/`.
3. Writes `/etc/ssh/sshd_config.d/10-pam-captcha.conf`.
4. Validates with `sshd -t`, then checks with `sshd -T` that the settings actually take effect: `UsePAM yes`, `KbdInteractiveAuthentication yes`, `PasswordAuthentication no`, and an `AuthenticationMethods` that allows keyboard-interactive. If another file wins (for example a `05-*.conf` with `PasswordAuthentication yes`), it names that file and stops.
5. Reloads `ssh.service` if it is running. Password logins still work here, just without a captcha yet.
6. Adds the captcha line to `/etc/pam.d/sshd`. From this moment the captcha is live.
7. Prints warnings for `Match` blocks elsewhere that change authentication for some users or hosts.

PAM changes take effect immediately while sshd settings need a reload, which is why PAM is edited last. If a step fails, or the run is interrupted (Ctrl-C, kill, a dropped SSH session), the backup is restored and ssh is reloaded again if needed.

### Change 1: `/etc/ssh/sshd_config.d/10-pam-captcha.conf` (new file)

```text
# Managed by pam-captcha-setup. Remove with: pam-captcha-setup disable
UsePAM yes
KbdInteractiveAuthentication yes
PasswordAuthentication no

# 10.0.0.0/8: public keys only, no captcha or password
Match Address 10.0.0.0/8
    AuthenticationMethods publickey
```

The `Match` block appears only with `--exempt`. `PasswordAuthentication no` does not stop password logins: passwords now go through keyboard-interactive, which is where the captcha runs. `10-` sorts before Ubuntu's `50-cloud-init.conf`, and in sshd the first value wins.

### Change 2: `/etc/pam.d/sshd` (two lines added)

```diff
 # PAM configuration for the Secure Shell service

 # Standard Un*x authentication.
+# pam-captcha-setup: do not edit this line or the next one
+auth requisite pam_captcha.so
 @include common-auth
```

`requisite` stops the auth stack on a wrong answer, so the password check is never reached. Options such as `len=8` or `randomstring math` appear on this line when you pass `--len` or `--math`.

### Expected output

```text
pam-captcha-setup: ssh reloaded
pam-captcha-setup: enabled. Backup of previous files: /var/backups/pam-captcha/20261109-172512-41873
pam-captcha-setup: PAM: auth requisite pam_captcha.so
pam-captcha-setup: public-key only from: 10.0.0.0/8
pam-captcha-setup: Keep your current session open and test a new login now:
pam-captcha-setup:   ssh -o PubkeyAuthentication=no -o PreferredAuthentications=keyboard-interactive USER@HOST
```

## Step 4: Verify

Check the status, then test the logins from a new terminal while the root session stays open.

```bash
sudo pam-captcha-setup status
```

```text
module: /usr/lib/x86_64-linux-gnu/security/pam_captcha.so
figlet: /usr/bin/figlet
PAM: auth requisite pam_captcha.so
sshd conf: /etc/ssh/sshd_config.d/10-pam-captcha.conf
effective for a public address:
  usepam yes
  kbdinteractiveauthentication yes
  passwordauthentication no
  authenticationmethods any
public-key only from: 10.0.0.0/8
```

Any line starting with `WARNING` needs action; see [Troubleshooting](#troubleshooting).

| # | Test (from a new terminal) | Expected result |
|---|---|---|
| 1 | `ssh -o PubkeyAuthentication=no -o PreferredAuthentications=keyboard-interactive USER@HOST`, type the word, then the password | The `Observe the picture below...` line, ASCII art, `Type the text above:`, then `Password:`, then a shell |
| 2 | Same command, type a wrong word | A new word each time (3 tries with default client settings), no password prompt, then `Permission denied (publickey,keyboard-interactive).` |
| 3 | `ssh USER@HOST` with a key | Logs in without any captcha |
| 4 (optional) | `ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password USER@HOST` | `Permission denied (publickey,keyboard-interactive).` The plain password method is closed, so the captcha cannot be skipped. |

Every attempt is logged to authpriv:

```bash
sudo grep pam_captcha /var/log/auth.log | tail
# or
sudo journalctl -u ssh --since -1h | grep pam_captcha
```

```text
pam_captcha(sshd:auth): user alice passed captcha from 192.0.2.10
pam_captcha(sshd:auth): user alice failed captcha from 203.0.113.7
```

Each failed answer waits 2 seconds before the next prompt. Only when all tests pass, close the root session and repeat on the next node.

## How logins behave after enabling

Only password logins from outside the exempt networks meet the captcha; key logins and the exempt networks never see it.

```mermaid
flowchart TD
    A[SSH connection] --> B{Exempt network?}
    B -- yes --> C["Public keys only<br/>no captcha, no password"]
    B -- no --> D{Key accepted?}
    D -- yes --> E[Shell, no captcha]
    D -- "no (password user)" --> F[Captcha: type the word]
    F --> G{Word correct?}
    G -- no --> H["New word, up to 3 tries<br/>then Permission denied"]
    G -- yes --> I[Password check]
    I -- correct --> J[Shell]
```

A wrong word never reaches the password check, so a bot guessing passwords is stopped at the captcha.

| Login | Result |
|---|---|
| Password, interactive client (OpenSSH, PuTTY) | Captcha, then password |
| Public key | Logs in, no captcha |
| Any method from an `--exempt` network | Public key only; password refused |
| Plain password method (`-o PreferredAuthentications=password`, sshpass) | Refused: `Permission denied (publickey,keyboard-interactive).` |
| Scripts or automation with passwords | Refused; move them to keys |
| Already open sessions during `enable` or `disable` | Stay connected (ssh is reloaded, not restarted) |

## Reference: everything that is touched

Two configuration files change when the captcha is enabled; everything else is package files or backups.

| Path | Created or changed by | Content | Removed by |
|---|---|---|---|
| `/etc/pam.d/sshd` (owned by openssh-server) | `enable` | 2 lines added above `@include common-auth` | `disable`, or package removal |
| `/etc/ssh/sshd_config.d/10-pam-captcha.conf` | `enable` | `UsePAM yes`, `KbdInteractiveAuthentication yes`, `PasswordAuthentication no`, optional `Match Address` blocks | `disable`, or package removal |
| `/var/backups/pam-captcha/<date>-<time>-<pid>/` | each `enable` and `disable` | `pam.d-sshd` (and `conf` if the drop-in existed), mode 700 | Not removed, even on purge; delete by hand when no longer needed |
| `/etc/pam.d/.pam-captcha.XXXXXX` | `enable` / `disable`, during the edit only | Temporary copy, renamed into place | Automatically, also on interruption |
| PAM module (`/usr/lib/...` on 24.04, `/lib/...` on 22.04) | package | `pam_captcha.so` | `apt remove` |
| `/usr/sbin/pam-captcha-setup` | package | Helper script | `apt remove` |
| `/usr/share/man/man8/`, `/usr/share/doc/libpam-captcha-hardened/` | package | Man pages, README, changelog, copyright | `apt remove` |
| `/run/sshd` | `enable` / `status`, only if missing | Empty directory sshd needs for `sshd -t` | Not needed |

**Services:** `ssh.service` is reloaded (SIGHUP) by `enable` and `disable` when it is running. Open sessions stay connected. Nothing else is restarted, and no firewall, user, key or `sshd_config` line is modified.

## Day-2 operations

The only routine risk is an openssh-server update replacing `/etc/pam.d/sshd`; everything else keeps the captcha as configured.

| Task | Command | What happens |
|---|---|---|
| Change options | `sudo pam-captcha-setup enable --exempt 10.0.0.0/8 --len 8` | Same steps as Step 3. The old captcha line and drop-in are replaced, never duplicated. |
| Upgrade the package | `sudo apt install ./libpam-captcha-hardened_<new>.deb` | Module and helper are replaced; captcha stays enabled and both config files are left as they are. Tested 1.0.2 → 1.0.3 and 1.0.1 → 1.0.2 on both releases, 1.0.0 → 1.0.2 on 24.04. |
| Turn off, keep package | `sudo pam-captcha-setup disable` | PAM line removed first, then the drop-in, then ssh reloaded. `/etc/pam.d/sshd` returns to its original bytes. |
| Uninstall | `sudo apt remove libpam-captcha-hardened` | The package runs `disable` itself before its files go, so password logins keep working. Removing `figlet` also removes this package, the same way. |
| Clean up backups | `sudo rm -r /var/backups/pam-captcha` | Optional; nothing reads them automatically. |
| Release upgrade 22.04 → 24.04 | After `do-release-upgrade`, install the 24.04 `.deb` | Install the 24.04 `.deb` right after the upgrade, then run `pam-captcha-setup status`. Tested: the module file survives the move from `/lib` to `/usr/lib`. |

### openssh-server updates

`/etc/pam.d/sshd` is a configuration file of openssh-server. If an update ships a new version of it, dpkg asks whether to keep yours.

- Answer **keep your currently-installed version** (the default, `N`). Choosing the maintainer's version drops the captcha line.
- unattended-upgrades does not install updates that would ask this question, so check `apt list --upgradable` now and then.
- `pam-captcha-setup status` then shows `WARNING: captcha is OFF ...`; run `sudo pam-captcha-setup enable` to put the line back.

Reinstalling or updating openssh-server without a changed PAM file keeps the captcha line (tested with `apt install --reinstall openssh-server`).

### Manual restore from a backup

Use only if the helper itself cannot be used:

```bash
sudo cp /var/backups/pam-captcha/<dir>/pam.d-sshd /etc/pam.d/sshd
sudo rm -f /etc/ssh/sshd_config.d/10-pam-captcha.conf
sudo sshd -t && sudo systemctl reload ssh
```

## Troubleshooting

Every `enable` error below leaves the server unchanged, or rolled back to the backup.

### Messages from `pam-captcha-setup enable`

| Message (after `pam-captcha-setup:`) | Cause | Fix |
|---|---|---|
| `/usr/bin/figlet missing. Install it first: apt install figlet` | figlet not installed | `sudo apt install figlet` |
| `pam_captcha.so not found in any PAM module directory` | Package files missing | Reinstall the `.deb` |
| `/etc/pam.d/sshd is a symlink (config management?)` | A tool manages the file | Add the two lines in that tool's template instead |
| `/etc/ssh/sshd_config does not include /etc/ssh/sshd_config.d/*.conf` | Customised `sshd_config` | Add `Include /etc/ssh/sshd_config.d/*.conf` as the first line |
| `current sshd config is already invalid; fix it before enabling` | Existing config error | Run `sudo sshd -t` and fix what it reports |
| `another file sets: PasswordAuthentication first (first value wins)` followed by `file:line` | A file sorting before `10-` or a line above the `Include` | Comment out the listed line, run `enable` again |
| `AuthenticationMethods is '...', which does not allow keyboard-interactive` | Global `AuthenticationMethods` excludes it | Add `keyboard-interactive` to it, or drop the line |
| `not a valid address/CIDR: ...` | Typo, leading zeros (`010.0.0.0/8`) or malformed IPv6 | Write it as `10.0.0.0/8` |
| `font ... is not usable for a captcha` | `--font` given `term`, `mnemonic`, `digital` or `ivrit` | Pick another font |
| `font ... not installed (/usr/share/figlet/....flf)` | Typo in the font name | List the fonts: `ls /usr/share/figlet/*.flf` |
| `invalid font name: ...` | A path or symbols in the name | Use a plain name such as `slant` |
| `sshd rejected the new configuration` | Usually host bits set in `--exempt`, e.g. `10.0.0.5/8` | Use the network address, e.g. `10.0.0.0/8` |
| `systemctl reload ssh failed; nothing was changed in PAM` | `ssh.service` could not reload | `sudo systemctl status ssh`, fix, run `enable` again |
| `rolled back, previous files restored from ...` | A step above failed or the run was interrupted | Read the line before it, fix, run `enable` again |

### Lines from `pam-captcha-setup status`

| Line | Meaning | Fix |
|---|---|---|
| `WARNING: captcha is OFF: ... has no captcha line` | `/etc/pam.d/sshd` was replaced, often by an openssh-server update | `sudo pam-captcha-setup enable` |
| `WARNING: PAM has the captcha but ... is missing` | Drop-in deleted by hand or by a tool | `sudo pam-captcha-setup enable` (or `disable`) |
| `WARNING: PasswordAuthentication is yes; clients using the plain 'password' method will fail to log in` | Another file overrides the drop-in | Find it with `grep -rn PasswordAuthentication /etc/ssh/`, fix, run `enable` |
| `Match blocks changing auth settings:` | A `Match User` / `Group` / `Address` block changes authentication for some connections | Check it still fits; not an error by itself |

### Symptoms

| Symptom | Likely cause | Check |
|---|---|---|
| Every password login is denied and no art is shown | figlet cannot run; the module fails closed | `grep 'figlet failed' /var/log/auth.log`, then `sudo apt install --reinstall figlet` |
| `Password:` appears with no captcha | Captcha line missing from PAM | `sudo pam-captcha-setup status` |
| Art looks broken | Terminal narrower than 80 columns | Widen the terminal; keep the default length 6 |
| Scripts using passwords (sshpass, expect) stop working | Expected: they cannot answer a captcha | Switch them to keys, and use `--exempt` for their network |
| A GUI client cannot log in with a password | It does not support keyboard-interactive | Use a key, or a client with keyboard-interactive support |
