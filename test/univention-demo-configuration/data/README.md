# Description
Script to import demo accounts.
This creates an example company with a small OU structure for different locations with roughly
- 60 users and computers
- 20 groups

# Process
- All files are copied from the local file to the UCS Primary:

      rsync -a data root@<ip>

- On the target host a customized import scripts is cerated for UDM:

      root@ucs-master:~/data# ./import.py > import.sh

- Start the import:

      root@ucs-master:~/data# sh import.sh

Import takes roughly 3-4 minutes.

# Pictures
Profile pictures are looked up as `images/<firstname>.<lastname>.jpg` (lower case, UTF-8 file names);
users without a matching file are created without a picture.

The pictures were created in December 2026 by Univention with ChatGPT (OpenAI)
image generation. Under OpenAI's terms of use, the output is owned by the account holder, who dedicates it
to the public domain under CC0 1.0 Universal (SPDX: `CC0-1.0`). The style reference was Univention's own
CC0 avatar set. No photographs, stock images, templates or other third-party material were used as input.
The avatars depict fictional people, not real persons.
