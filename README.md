# Cash or Crash

Run a risky bridging loan company, gamble on deals, and grow your cash before you go bust.

Cash or Crash is an interactive story game built with **Python**, **Streamlit** and **Gemini AI**. You start a bridging loan company with £100,000 and have one year to grow it to £250,000. Every choice is a risk: pitch to investors, hire experts, lend money on property deals and decide whether to trust a shady buyer.

## Play it online

**[Play Cash or Crash here](https://cash-or-crash.streamlit.app/)**

No download needed. It works in any web browser.

## How to play

1. Name your company and click **Open for business**.
2. Work through 7 scenes, making a choice in each one.
3. Watch your **cash**, **reputation** (out of 5) and **items** at the top of the screen.
4. Reach £250,000 by year-end without your cash hitting £0.

| Scene | Your choice |
| --- | --- |
| 1. Investor pitch | Bold pitch (wins on 5–6) or safe pitch (wins on 3+) |
| 2. Build your team | Hire a lawyer (Legal Team) or a surveyor (Valuation Report) |
| 3. Auction buyer | Lend £60,000 or pass |
| 4. Risky developer | Lend £80,000 or pass |
| 5. Shady cash buyer | Check the papers or take the £40,000 fee |
| 6. Interest rate shock | A random event decides how much you lose |
| 7. Year-end accounts | The auditors decide your ending |

## Features

- **Dice rolls** decide whether pitches and deals succeed.
- **Items change the game:** the Valuation Report adds +1 to deal rolls, and the Legal Team recovers 70% of a bad loan and spots fake papers.
- **Random event:** the interest rate shock uses `random.randint`.
- **Resource limits:** cash can't go below £0, and reputation stays between 0 and 5.
- **Eight endings** that depend on your cash, reputation and choices (see below).
- **Restart** at any time from the sidebar.
- **Gemini AI narration** describes what happens. Python always decides the outcome first, and the game still works if the AI is unavailable.
- **Loading messages** like "Calling the borrower..." show while Gemini is writing, and Gemini gives up after 15 seconds so the game never gets stuck.

## The eight endings

| Ending | How you get it |
| --- | --- |
| 👑 City legend | £250,000 or more **and** reputation 4 or higher |
| 🏆 Big-time lender | £250,000 or more |
| 🤝 Honest hero | Missed the target, but reported the shady buyer and kept reputation 4 or higher |
| 🛡️ Played it safe | Passed on both loan deals |
| 😬 Hanging by a thread | Survived the year with less than £50,000 |
| 🙂 Still standing | Survived the year but missed the target |
| 💥 Bust | Your cash hit £0 |
| 🚨 Shut down | You took the shady fee and the auditors found it |

## How to run it

1. Install the libraries:
   ```
   py -m pip install -r requirements.txt
   ```
2. Optional: to turn on AI narration, create a file called `.env` in this folder containing your Gemini API key:
   ```
   GEMINI_API_KEY=your-key-here
   ```
   The `.env` file is listed in `.gitignore`, so it is never uploaded to GitHub.
3. Run the game:
   ```
   py -m streamlit run cash_or_crash.py
   ```

## Built with

- Python
- Streamlit
- Google Gemini (`google-genai`)
- python-dotenv

Made by Reem Jouzaa as part of the Code Nation Level 2 Coding with AI course.
