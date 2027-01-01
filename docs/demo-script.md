# Demo Script

All files are in `demo_inputs/sir_demo/`. Each inspection takes about 35 to 60 seconds.

## Before the demo (10 minutes early)

1. Plug in the charger and close other heavy programs.
2. Double-click `run_workbench.bat`. The browser opens by itself.
3. Run file 1 once as a warm-up. The first run is the slowest.
4. Turn off Wi-Fi and unplug any network cable.

## The demo

Pick the task card, upload the files, press Run, and read the coloured **DECISION** box.

| # | Task card | Upload | Expected result | What to say |
| :- | :--- | :--- | :--- | :--- |
| 1 | Document / inspection | `1_good_report.txt` and `severstal_clean_steel.png` | **APPROVED** (green) | All four SOP checks passed and the photo matches clean steel. |
| 2 | Document / inspection | `2_bad_report.txt` | **REJECT** (red) | It lists every limit that was broken. |
| 3 | Image | `3_cracked_steel.jpg` | **REJECT** (red) | The classifier never saw this photo in training. |
| 4 | Image | `4_scratched_steel.jpg` | **MANUAL REVIEW** (amber) | A photo cannot show depth, so it asks an engineer. |
| 5 | Document / inspection | `5_nonsense.txt` | **MANUAL REVIEW** (amber) | It does not approve things it does not understand. |
| 6 | Calculation | nothing, use the filled-in text | PDF report | Pitting factor 1.5, and the 1.5 mm pit breaks the 0.30 mm limit. |
| 7 | Data | `test_data/Steel_industry_data.csv` | Excel file | Real statistics from the uploaded file. |
| 8 | Code | `6_buggy_code.py`, and type "Find and fix the error in this Python code." | Fixed code | Without Docker it says NOT RUN. With Docker it also runs the code. |

Between tasks, click the next task card. That clears the old files and starts a new task.

## Questions you may be asked

- **Where is the data from?** 1,746 defect photos from the NEU-CLS dataset (Northeastern University, China) and 631 real
  steel photos from the Severstal Kaggle competition.
- **How accurate is it?** 48 of 48 on defect photos kept out of training, and about 98% in cross-validation. On unseen clean
  photos it was sure about 33 of 76 and sent nearly all the rest to a person. None of 34 unseen Severstal defects were called clean.
- **Does the AI decide?** No. Fixed SOP rules decide. The language model writes the explanation.
- **Is it really offline?** Yes. Models, search, photos and the database are all on this laptop. Wi-Fi is off.
- **Are any photos AI-generated?** The ones in `test_data/normal_reference*` are. They are not used for training or in this demo.
