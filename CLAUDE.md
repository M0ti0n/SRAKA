# Rules for working on SRAKA

- Write, test, commit and push. **Do not publish a release until the owner says "go".** The release is made by starting the workflow `build` by hand.
- This repository is public: no company name, people's names, server names, addresses, keys or real drawings and drawing numbers. Examples: `N26-0700`, `1700-10-01 OHIŠJE.dwg`, `D:\DXF`.
- Everything is in English (American spelling), also the window: the owner decided so on 28 Dec 2026.
- There are two windows, `window/` (Windows) and `linux/`. They look and say the same: change them together.
- The owner is not a programmer.
- `engine/convert.py` knows nothing of the window, so that the other programs of the family can use it on a server.
- Pin exact versions, and everything downloaded by its SHA-256.
- If something cannot be tested, say so. No real Inventor drawing is in the tests: whatever changes how views are read has to be tried on real ones by the owner.
