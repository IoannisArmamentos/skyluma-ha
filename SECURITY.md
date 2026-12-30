# Security policy

## Supported versions

Security fixes are made for the latest release only. Update before you report a
problem, if you can.

## Reporting a vulnerability

Do not put the details of a security problem in a public issue.

1. Open the [Security tab](https://github.com/IoannisArmamentos/skyluma-ha/security)
   of this repository. If it offers **Report a vulnerability**, use that: only you
   and the maintainer can read the report.
2. If it does not, [open an issue](https://github.com/IoannisArmamentos/skyluma-ha/issues/new)
   that says only that you found a security problem and would like to report it in
   private. Name neither the problem nor the affected part. The maintainer then opens
   a private way to send the details.

Useful in the private report: the version of SkyLuma and of Home Assistant, what an
attacker could do, and how to repeat it. Leave out tokens, your address and
diagnostics you have not read.

SkyLuma is maintained by one person in their spare time, so an answer can take some
days. Please allow time for a fix before you publish anything.

## What belongs here

This repository is the integration for Home Assistant, with its dashboard card and
blueprints. Report a problem in Home Assistant itself to
[Home Assistant](https://www.home-assistant.io/security/). What the integration sends
and stores is under [What is sent, and to whom](docs/data-source.md#what-is-sent-and-to-whom).
