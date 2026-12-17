# Building and installing on RHEL 8.10 (and Rocky/Alma 8, RHEL 9)

Tested target: RHEL 8.10 (OpenSSH 8.0p1, glibc 2.28, Linux-PAM 1.3.1, kernel 4.18).
The same spec works on RHEL/Rocky/Alma 9 unchanged.

## 1. Prerequisites

figlet is not in the RHEL base repos; it is in EPEL.

```bash
# EPEL (RHEL/Rocky/Alma 8 or 9)
dnf install -y epel-release
dnf install -y figlet

# build toolchain
dnf install -y gcc make pam-devel rpm-build rpmdevtools
```

Air-gapped nodes: pre-stage the `figlet` RPM (and its EPEL dependency, if any)
and `dnf install ./figlet-*.rpm`. The captcha **fails closed** without figlet,
so figlet must be present on every node where the captcha is enabled.

## 2. Build the binary RPM

Simplest - rebuild the shipped source RPM (produces the x86_64 binary, linked
against this host's glibc, which is why it must be built on RHEL 8.10, not
cross-built elsewhere):

```bash
rpmbuild --rebuild libpam-captcha-hardened-1.1.0-1.src.rpm
ls ~/rpmbuild/RPMS/x86_64/libpam-captcha-hardened-1.1.0-1.*.x86_64.rpm
```

Or from the tarball (the spec is at the tree root inside it):

```bash
rpmbuild -ta libpam-captcha-hardened-1.1.0.tar.gz
```

Or the classic layout:

```bash
rpmdev-setuptree
cp libpam-captcha-hardened-1.1.0.tar.gz ~/rpmbuild/SOURCES/
rpmbuild -ba libpam-captcha-hardened.spec   # spec also ships beside this file
```

`%check` runs the full functional suite where `pam_start_confdir()` exists
(Linux-PAM >= 1.4, i.e. RHEL 9). On RHEL 8 (pam 1.3.1) it has no such symbol,
so `%check` does a build-and-load smoke check instead and the build still
passes. The module itself builds fine against pam 1.3.1 — only the test
*harness* needs 1.4. The full suite (41 tests, incl. the glibc-2.28 fd-close
fallback and valgrind-clean) was run at build time on the source.

## 3. Install

```bash
dnf install -y ./libpam-captcha-hardened-1.1.0-1.*.x86_64.rpm
# module -> /usr/lib64/security/pam_captcha.so, helper -> /usr/sbin/pam-captcha-setup
```

## 4. Enable (keep your current SSH session open)

```bash
pam-captcha-setup status          # sanity: module + figlet found
pam-captcha-setup enable --exempt 10.0.0.0/8 --exempt 172.16.0.0/12
# Default font is now "bubble" (8 chars, mixed case, case-sensitive). It is
# near-plain text, so it stops scanners but a targeted script can read it;
# enable prints a warning. For ASCII-art instead: enable --font big,slant,banner
# --exempt <CIDR>: those networks use public keys only (no captcha, no
# password) - keep Slurm/pdsh/BCM/Ansible working and block password guessing.
```

On RHEL 8 the helper automatically:
- writes `ChallengeResponseAuthentication yes` (not `KbdInteractiveAuthentication`
  — that keyword does not exist in OpenSSH 8.0),
- adds `Include /etc/ssh/sshd_config.d/*.conf` at the top of
  `/etc/ssh/sshd_config` if it is missing (RHEL 8 default has no drop-in dir),
- uses `sshd.service` for reloads,
- installs the PAM line into `/etc/pam.d/sshd`.

**Before closing your session**, test a new login from another terminal:

```bash
ssh -o PubkeyAuthentication=no -o PreferredAuthentications=keyboard-interactive USER@HOST
```

Rollback is automatic on any failure; to turn it off: `pam-captcha-setup disable`.

## 5. SELinux

Usually nothing to do. After the first login check for denials and, only if
present, install a small policy. See `selinux/README.md`.

## 6. What differs from the Debian/Ubuntu build (1.0.3)

| Area | Ubuntu 22.04/24.04 | RHEL 8.10 |
|------|--------------------|-----------|
| fd close in child | `closefrom()` (glibc 2.35) | `/proc/self/fd` fallback (glibc 2.28, no close_range on 4.18) |
| PAM module dir | `/usr/lib/<triplet>/security` | `/usr/lib64/security` |
| kbd-interactive keyword | `KbdInteractiveAuthentication` | `ChallengeResponseAuthentication` (OpenSSH 8.0) |
| ssh unit | `ssh.service` | `sshd.service` |
| drop-in Include | present by default | added by the helper if missing |
| figlet | universe repo | EPEL |
| `%check` suite | full (pam 1.5) | smoke only (pam 1.3.1, no pam_start_confdir) |

The C source and the helper are a single codebase that detects all of the above
at build/run time; there is no RHEL-only fork to maintain.
