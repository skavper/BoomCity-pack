# BoomCity texture pack: rules for every Claude

Two people work here, each with their own Claude. BoomCity runs Paper 26.2 on Minehut.

1. Run `git pull` before you start.
2. Put new files in your own folder, `pack/assets/<name>/`. Only small letters, numbers, `_`, `-` and `.` in file names.
3. Do not change `pack/assets/boom/` by hand. It fits the BoomVoxels plugin exactly.
4. Do not delete or overwrite files of the other person without asking your own person first.
5. Do not add textures you have no right to share.
6. Run `python3 tools/build.py`. It checks the pack and makes the zip and the sha1 again.
7. Commit the zip and the sha1 with your change, then push to `main`.
8. If the push is refused because the other person was faster: `git pull --rebase`. If only the zip and the sha1 clash, run
   `python3 tools/build.py` again and go on. Never force push.

After a push the server needs the new sha1, or players keep the old pack.
Never put passwords or tokens in this repo.
