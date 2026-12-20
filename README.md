# EML-2-MBOX


Combine a folder of `.eml` files into a single `.mbox` file. Needs Python 3.9+ and nothing else.

```sh
python3 eml2mbox.py
```

It asks which folder to use and what to call the mbox file. Press Enter to accept the suggested name.

You can also skip the questions:

```sh
python3 eml2mbox.py path/to/folder              # creates <folder name>.mbox here
python3 eml2mbox.py path/to/folder mail.mbox    # choose the output file
```

Only `.eml` files are used; anything else in the folder is ignored. Subfolders are included, and messages are ordered oldest first. The original `.eml` files are not changed.
An existing mbox is only replaced if you say yes when asked, or pass `--force` when skipping the questions.
