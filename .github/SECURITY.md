# Security Policy

## Supported versions

Only the latest release receives security fixes.

## Reporting a vulnerability

Please do not open a public issue for security problems.

* Use GitHub's private reporting: **Security → Report a vulnerability** in this repository.
* Or email alonebown@gmail.com with the subject `DiskWiper security`.

Include the DiskWiper version, Windows version, steps to reproduce and the impact. You can expect a reply within a few days; a fix is released as soon as it is ready and the reporter is credited unless they prefer otherwise.

## What counts

DiskWiper runs as administrator and writes to raw disks, so these are treated as security issues:

* wiping, partitioning or formatting a drive that was not selected, or the system disk
* bypassing the system disk lock or the drive identity re-check
* running arbitrary commands or code through crafted SMART data, drive names or settings files
* bundled components (smartctl) with known vulnerabilities

System programs (`powershell`, `diskpart`, `explorer`) and the bundled `smartctl` are started only by full path, never through `PATH`; a way to make DiskWiper start a substituted program is a vulnerability.

Antivirus false positives are not vulnerabilities: report them in a regular issue.
