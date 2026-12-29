UK FIELD MANUAL BUILDER — MAC EDITION
======================================

WHAT THIS IS
A local Python app for building and maintaining a detailed 20,000-word UK survival and practical engineering manual. It includes 20 chapter structures and detailed writing prompts, a live word counter, search, chapter editing, Markdown preview, JSON backup/import, and export to a standalone offline HTML book.

RUN ON MAC
1. Unzip the download.
2. Open Terminal.
3. Type: cd 
4. Drag the unzipped UK_Field_Manual_Builder folder into Terminal, then press Return.
5. Type: python3 app.py
6. Your browser opens http://127.0.0.1:8765.
7. Keep the Terminal window open while editing. Press Control-C to stop.

No pip installs, internet, account, API key or third-party package is required. It uses Python's standard library and your browser.
If port 8765 is already in use, close the other local app or change PORT near the top of app.py.

HOW TO BUILD THE 20,000-WORD BOOK
- Use the 20 chapter templates as a structure.
- Add detailed explanations, numbered procedures, diagrams (you can insert Markdown image references if the image is local), troubleshooting tables, UK-specific notes and exact offline references.
- The live counter totals all chapter titles and text. Aim for around 1,000 words per chapter.
- Save changes regularly. Data is stored in manual.json beside app.py.
- Use Export offline book to create a single HTML book that works without the Python server or internet.
- Use Backup JSON to keep a separate copy of your editable source.

IMPORTANT
The app is a writing and organisation tool. It does not autonomously research or generate verified 20,000 words, and it does not download websites. Do not treat its starter prompts as completed technical guidance. Verify medical, legal, emergency-number and technical information against current authoritative sources and exact manufacturer manuals. Add local utility numbers before an outage. Phone calls still require a working telephone network.
