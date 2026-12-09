# Security policy

## Reporting a vulnerability

Please don't report security problems in public issues or pull requests.

Report them privately through GitHub instead: open the repository's
[Security tab](https://github.com/Beiri/bambu-connect-plugin/security) and choose
**Report a vulnerability**. Only the maintainer can see the report, and we can discuss and fix the
problem there before anything is made public.

Please include:

- what an attacker could do, and what they need to do it;
- the steps or the file that reproduces the problem;
- your OrcaSlicer version, your operating system and the plugin version (**File › Plugins**).

This is a project maintained by one person in their spare time, so replies are best effort. Once a fix
is released, the advisory is published and you're credited, unless you'd rather not be.

## Supported versions

Only the latest release gets security fixes. OrcaSlicer offers updates from OrcaCloud in
**File › Plugins**.

## Scope

In scope:

- [`bambu_connect.py`](bambu_connect.py), including how it uses the permissions it asks OrcaSlicer
  for, the files it writes and the link it opens;
- the release pipeline in [`.github/workflows`](.github/workflows) that publishes the plugin to
  GitHub Releases and OrcaCloud.

Out of scope, so please report them to their own projects:

- OrcaSlicer itself and its plugin runtime: [OrcaSlicer](https://github.com/OrcaSlicer/OrcaSlicer);
- Bambu Connect and Bambu Lab printers: Bambu Lab.
