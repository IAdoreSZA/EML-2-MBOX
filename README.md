# EML-2-MBOX


Combine a folder of `.eml` files into a single `.mbox` file. Needs Python 3.9+ and nothing else.

```sh
python3 eml2mbox.py path/to/folder              # creates <folder name>.mbox here
python3 eml2mbox.py path/to/folder mail.mbox    # choose the output file
```

Only `.eml` files are used; anything else in the folder is ignored. Subfolders are included, and messages are ordered oldest first. The original `.eml` files are not changed.
An existing output file is only overwritten with `--force`.
