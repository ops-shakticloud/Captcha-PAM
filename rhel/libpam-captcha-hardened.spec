Name:           libpam-captcha-hardened
Version:        1.1.0
Release:        1%{?dist}
Summary:        Hardened figlet text CAPTCHA PAM module for SSH password logins

# Based on Jordan Sissel's pam_captcha (BSD). See the source header and debian/copyright.
License:        BSD
URL:            https://github.com/minos-org/libpam-captcha
Source0:        %{name}-%{version}.tar.gz

BuildRequires:  gcc
BuildRequires:  make
BuildRequires:  pam-devel

# figlet lives in EPEL on RHEL/Rocky/Alma. Enable EPEL before installing:
#   dnf install -y epel-release   (RHEL/Rocky/Alma 8/9)
Requires:       figlet
Requires:       pam
Requires:       openssh-server

%description
pam_captcha shows a figlet text CAPTCHA during SSH keyboard-interactive
authentication, stopping scripted password brute force. This is a hardened
rewrite of the upstream module:

  * challenge from getrandom() (upstream used srand(time()), so the answer
    could be computed from the server clock without reading the art)
  * figlet is run with fork/execv (no shell), output read with a bound
  * no crash on client disconnect, missing option, or missing figlet
  * fails closed with a syslog error if figlet cannot run
  * portable fd-close for glibc < 2.34 (RHEL 8 has no closefrom/close_range)

The pam-captcha-setup helper enables, disables and inspects the captcha,
backing up and rolling back sshd/PAM config on any failure. It auto-detects
the platform: the keyboard-interactive keyword (ChallengeResponseAuthentication
on OpenSSH < 8.7 / RHEL 8, KbdInteractiveAuthentication on >= 8.7), the ssh unit
name, the PAM module directory, and adds the sshd_config.d Include if missing.

%prep
%autosetup -n %{name}-%{version}

%build
# Hardened build using the distro's optflags; module-specific hardening kept.
# -Werror is dropped for packaging so a newer gcc's warnings cannot fail the build.
make %{?_smp_mflags} \
    CC="gcc" \
    CFLAGS="%{optflags}" \
    CPPFLAGS="-D_FORTIFY_SOURCE=2" \
    LDFLAGS="%{?__global_ldflags} -Wl,-z,relro,-z,now" \
    WERROR= \
    pam_captcha.so

%install
# %{_libdir} is /usr/lib64 on x86_64 RHEL/Rocky/Alma; this is the PAM module dir.
make install \
    DESTDIR=%{buildroot} \
    PAMDIR=%{_libdir}/security \
    SBINDIR=%{_sbindir}

install -d -m 0755 %{buildroot}%{_mandir}/man8
install -m 0644 debian/pam_captcha.8        %{buildroot}%{_mandir}/man8/pam_captcha.8
install -m 0644 debian/pam-captcha-setup.8  %{buildroot}%{_mandir}/man8/pam-captcha-setup.8

%check
# The functional harness needs pam_start_confdir() (Linux-PAM >= 1.4). RHEL 8
# ships pam 1.3.1, so run the full suite only where the symbol exists; otherwise
# fall back to a build-and-load smoke check so the build still completes.
set -e
if printf '#include <security/pam_appl.h>\nint main(void){return (void*)pam_start_confdir==0;}\n' \
    | gcc -x c - -lpam -o /dev/null 2>/dev/null; then
    echo "pam_start_confdir present: running full functional suite"
    make %{?_smp_mflags} CC=gcc WERROR= tests/harness
    FIGLET=$(command -v figlet || echo /usr/bin/figlet) \
        sh tests/run_tests.sh ./pam_captcha.so ./tests/harness
else
    echo "pam_start_confdir not available (Linux-PAM < 1.4); skipping harness tests."
    echo "Smoke check: module built and is a loadable PAM object:"
    test -f pam_captcha.so
    gcc -shared -fPIC -o /dev/null -xc /dev/null   # toolchain sanity
    nm -D pam_captcha.so | grep -q pam_sm_authenticate
    echo "OK: pam_sm_authenticate present in pam_captcha.so"
fi

%files
%license debian/copyright
%doc README.md
%{_libdir}/security/pam_captcha.so
%{_sbindir}/pam-captcha-setup
%{_mandir}/man8/pam_captcha.8*
%{_mandir}/man8/pam-captcha-setup.8*

%changelog
* Wed Dec 16 2026 Pravin <pravinpawar112@gmail.com> - 1.1.0-1
- RHEL/RPM port. Portable fd-close for glibc < 2.34 (RHEL 8 has no
  closefrom/close_range); pam-captcha-setup auto-detects the keyboard-
  interactive keyword, ssh unit name, PAM module dir, and adds the
  sshd_config.d Include when missing. Behaviour otherwise identical to 1.0.3.
