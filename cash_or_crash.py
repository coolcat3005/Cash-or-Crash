# ================================================================
# CASH OR CRASH
# Run a risky bridging loan company and grow your cash before you go bust.
# Run with: py -m streamlit run cash_or_crash.py
#
# Includes:
#   Day 2 - start screen, 7 scenes, choice buttons, cash/reputation/items display
#   Day 3 - dice rolls, item bonuses, random rate shock, cash and reputation
#           limits, crash at £0 and Gemini narration (with a fallback)
#   Day 4 - eight endings that depend on cash, reputation and choices,
#           ending summary with Gemini narration, and restart
# ================================================================

import os
import random

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

# ================================================================
# 0. GEMINI SETUP
# The API key lives in a .env file, which .gitignore keeps off GitHub.
# No key = client is None, and the game uses normal text instead.
# ================================================================
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
# timeout=15000 means Gemini gives up after 15 seconds, so the game never gets stuck
client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(timeout=15000),
) if api_key else None

# ================================================================
# 1. PAGE SETUP
# ================================================================
st.set_page_config(page_title="Cash or Crash", page_icon="💸", layout="centered")
st.title("💸 Cash or Crash")

# ================================================================
# 2. GAME SETUP
# Streamlit reruns this file on every click, so everything the game
# needs to remember is kept in st.session_state.
# ================================================================

if "game_started" not in st.session_state:
    st.session_state.game_started = False


def start_game(company):
    """Set the starting values for a new company."""
    st.session_state.game_started = True
    st.session_state.company = company
    st.session_state.cash = 100000
    st.session_state.reputation = 3
    st.session_state.max_reputation = 5
    st.session_state.inventory = []
    st.session_state.scenes = ["pitch", "team", "auction", "developer",
                               "shady_buyer", "rate_shock", "year_end"]
    st.session_state.scene_number = 0
    st.session_state.result_type = ""
    st.session_state.result_message = ""
    st.session_state.action_complete = False
    st.session_state.game_over = ""
    st.session_state.took_shady_fee = False
    st.session_state.reported_shady = False
    st.session_state.deals_passed = 0


def restart_game():
    """Clear everything and go back to the start screen."""
    st.session_state.clear()
    st.rerun()


def continue_game():
    """Clear the last result and move to the next scene."""
    st.session_state.scene_number += 1
    st.session_state.result_type = ""
    st.session_state.result_message = ""
    st.session_state.action_complete = False
    st.rerun()


def get_current_scene():
    """Use the scene number to find the current scene's name."""
    return st.session_state.scenes[st.session_state.scene_number]


# ================================================================
# 3. RESOURCE AND ITEM FUNCTIONS
# ================================================================

def change_cash(amount):
    """Add or take away cash. Cash can never go below £0.
    If cash hits £0, the company is bust and the game ends."""
    st.session_state.cash = max(0, st.session_state.cash + amount)
    if st.session_state.cash == 0:
        st.session_state.game_over = "bust"


def change_reputation(amount):
    """Keep reputation between 0 and the maximum (5)."""
    new_rep = st.session_state.reputation + amount
    st.session_state.reputation = max(0, min(st.session_state.max_reputation, new_rep))


def add_item(item):
    """Add an item once, so clicking twice doesn't add it twice."""
    if item not in st.session_state.inventory:
        st.session_state.inventory.append(item)


def has_item(item):
    """Check if the player has an item."""
    return item in st.session_state.inventory


def roll_dice(bonus=0):
    """Roll a 6-sided dice and add any item bonus."""
    return random.randint(1, 6) + bonus


def dice_text(roll, bonus):
    """Explain the roll to the player, e.g. 'You rolled 4 (+1 Valuation Report) = 5'."""
    if bonus:
        return f"🎲 You rolled {roll - bonus} (+{bonus} Valuation Report) = {roll}."
    return f"🎲 You rolled {roll}."


def run_deal(loan, interest, target, scene_name):
    """Run a loan deal. Python decides the outcome with a dice roll FIRST,
    then Gemini only describes what already happened."""
    bonus = 1 if has_item("Valuation Report") else 0
    roll = roll_dice(bonus)
    if roll >= target:
        change_cash(interest)
        outcome = f"The borrower repays the loan with {money(interest)} interest"
        set_result("good", f"{dice_text(roll, bonus)} Repaid! +{money(interest)}.",
                   scene_name,
                   f"lend {money(loan)}",
                   outcome,
                   "The borrower pays you back on time, with interest.")
    else:
        if has_item("Legal Team"):
            lost = int(loan * 0.3)
            change_cash(-lost)
            outcome = f"The borrower defaults, but the lawyer recovers 70% so the player loses {money(lost)}"
            fallback = "The borrower defaults, but your lawyer recovers most of the money."
        else:
            lost = loan
            change_cash(-lost)
            outcome = f"The borrower defaults and the player loses the whole {money(lost)} loan"
            fallback = "The borrower stops answering your calls. The money is gone."
        set_result("bad", f"{dice_text(roll, bonus)} Default! -{money(lost)}.",
                   scene_name, f"lend {money(loan)}", outcome, fallback)


# ================================================================
# 3b. GEMINI NARRATION
# ================================================================

def generate_story(scene, action, outcome, fallback):
    """Ask Gemini to describe an outcome Python has ALREADY decided.
    If there's no key or Gemini fails, return the normal fallback text."""
    if client is None:
        return fallback

    items = ", ".join(st.session_state.inventory) or "nothing"
    prompt = f"""
You are the narrator of a business game called Cash or Crash, about running a risky bridging loan company in London.

Company: {st.session_state.company}
Scene: {scene}
Cash: {money(st.session_state.cash)}
Items: {items}

Action: {action}
Outcome: {outcome}

Describe what happens in 30-50 words.
Use second person and a tense, exciting business tone.
Do not change the outcome, the cash amounts or the items.
Do not introduce new choices.
"""
    try:
        interaction = client.interactions.create(
            model="gemini-3.5-flash-lite",
            input=prompt,
            generation_config={"thinking_level": "minimal"},
        )
        if interaction.output_text:
            return interaction.output_text
        return fallback
    except Exception:
        return fallback


# ================================================================
# 4. DISPLAY FUNCTIONS (keep every scene looking the same)
# ================================================================

def money(amount):
    """Format a number as pounds, e.g. 100000 -> £100,000."""
    return f"£{amount:,}"


def show_scene(title, description):
    """Show a scene heading and description."""
    st.header(title)
    st.write(description)


def show_player_info():
    """Show cash, reputation and inventory at the top of each scene."""
    st.subheader(f"🏢 {st.session_state.company}")
    cash_col, rep_col = st.columns(2)
    with cash_col:
        st.metric("💷 Cash", money(st.session_state.cash))
    with rep_col:
        st.metric("⭐ Reputation", f"{st.session_state.reputation} / {st.session_state.max_reputation}")
    items = ", ".join(st.session_state.inventory) if st.session_state.inventory else "nothing yet"
    st.write(f"🎒 Items: {items}")
    st.caption(f"Scene {st.session_state.scene_number + 1} of {len(st.session_state.scenes)}")
    st.progress((st.session_state.scene_number + 1) / len(st.session_state.scenes))
    st.divider()


# Fun loading messages shown while Gemini writes the story
LOADING_MESSAGES = [
    "📞 Calling the borrower...",
    "🧮 Counting the cash...",
    "🏦 Waiting for the bank transfer...",
    "📄 Checking the paperwork...",
    "🤝 Shaking hands on the deal...",
]


def set_result(result_type, message, scene=None, action="", outcome="", fallback=""):
    """Save what happened so it stays on screen after the rerun.
    The result is saved FIRST (with the normal fallback text), so if the player
    clicks again while Gemini is thinking, they can't get the money twice.
    Then Gemini is asked for a better description."""
    st.session_state.result_type = result_type
    st.session_state.result_message = f"{message} {fallback}".strip()
    st.session_state.action_complete = True
    if scene:
        with st.spinner(random.choice(LOADING_MESSAGES), show_time=True):
            story = generate_story(scene, action, outcome, fallback)
        st.session_state.result_message = f"{message} {story}".strip()
    st.rerun()


def show_result():
    """Show the result in a colour that matches what happened."""
    kind = st.session_state.result_type
    message = st.session_state.result_message
    if kind == "good":
        st.success(message)
    elif kind == "bad":
        st.error(message)
    else:
        st.info(message)


def show_continue_button(text="Continue"):
    """Only show Continue once the player has made their choice."""
    if st.button(text):
        continue_game()


# ================================================================
# 4b. ENDINGS
# Each ending has a title, a message and a fallback description.
# Python picks the ending; Gemini only describes it.
# ================================================================
ENDINGS = {
    "city_legend": ("👑 CASH: City legend!", "success",
                    "You beat the £250,000 target AND kept an excellent reputation",
                    "Rich and respected. Newspapers call you the most trusted lender in London."),
    "big_lender": ("🏆 CASH: Big-time lender!", "success",
                   "You smashed the £250,000 target",
                   "Investors are queuing up to work with you. Your company is the talk of the City."),
    "honest_hero": ("🤝 CASH: Honest hero", "success",
                    "You missed the target, but reported the shady buyer and kept an excellent reputation",
                    "You didn't make a fortune, but everyone knows your word is good. Clients trust you."),
    "played_safe": ("🛡️ CASH: Played it safe", "info",
                    "You passed on both loan deals and ended the year without taking big risks",
                    "No big wins, no big losses. Your bank manager is happy, but your investors are bored."),
    "hanging_on": ("😬 CASH: Hanging by a thread", "info",
                   "You survived the year, but with less than £50,000 left",
                   "You count every penny and hope next year is kinder."),
    "still_standing": ("🙂 CASH: Still standing", "info",
                       "You survived the year but missed the £250,000 target",
                       "It was a tough year, but your doors are still open. There's always next year."),
    "bust": ("💥 CRASH: Bust!", "error",
             "Your cash hit £0 and the company went bust",
             "The bailiffs arrive to take the office furniture. Your company is finished."),
    "shut_down": ("🚨 CRASH: Shut down by the regulator", "error",
                  "The regulator found the shady cash fee during your year-end audit",
                  "Officers march into your office with a warning letter. Your licence is cancelled."),
}


def show_ending(ending):
    """Show the ending screen: result, Gemini description, summary and restart."""
    title, style, outcome, fallback = ENDINGS[ending]
    st.header(title)
    ending_number = list(ENDINGS).index(ending) + 1
    st.caption(f"Ending {ending_number} of {len(ENDINGS)}. Play again to find the others!")

    # Generate the description once and save it, so it doesn't change on every click
    if "ending_story" not in st.session_state:
        st.session_state.ending_story = fallback
        with st.spinner("📒 The auditors are checking your books...", show_time=True):
            st.session_state.ending_story = generate_story("Ending", "reach the end of the year",
                                                           outcome, fallback)
    if style == "success":
        st.balloons()
        st.success(st.session_state.ending_story)
    elif style == "error":
        st.error(st.session_state.ending_story)
    else:
        st.info(st.session_state.ending_story)

    # Summary of how the player did
    st.subheader("Your year in numbers")
    cash_col, rep_col, scene_col = st.columns(3)
    with cash_col:
        st.metric("💷 Final cash", money(st.session_state.cash),
                  delta=money(st.session_state.cash - 100000).replace("£-", "-£"))
    with rep_col:
        st.metric("⭐ Reputation", f"{st.session_state.reputation} / {st.session_state.max_reputation}")
    with scene_col:
        st.metric("📍 Scenes played", f"{st.session_state.scene_number + 1} of {len(st.session_state.scenes)}")
    items = ", ".join(st.session_state.inventory) if st.session_state.inventory else "none"
    st.write(f"🎒 Items collected: {items}")

    if st.button("🔄 Play again"):
        restart_game()


def choose_year_end_ending():
    """Decide the ending at year-end. The order matters: the first match wins."""
    cash = st.session_state.cash
    rep = st.session_state.reputation
    if st.session_state.took_shady_fee:
        return "shut_down"
    if cash >= 250000 and rep >= 4:
        return "city_legend"
    if cash >= 250000:
        return "big_lender"
    if st.session_state.reported_shady and rep >= 4:
        return "honest_hero"
    if cash < 50000:
        return "hanging_on"
    if st.session_state.deals_passed == 2:
        return "played_safe"
    return "still_standing"


# ================================================================
# 5. SIDEBAR
# ================================================================
with st.sidebar:
    st.header("How to play")
    st.write("You run a bridging loan company. You lend money for a few weeks "
             "on property deals and earn interest. Grow your cash to £250,000 "
             "by year-end. If your cash hits £0, you crash.")
    if client is None:
        st.caption("🤖 AI narration is off (no API key found). The game works as normal.")
    else:
        st.caption("🤖 AI narration is on (Gemini).")
    if st.session_state.game_started:
        if st.button("🔄 Restart game"):
            restart_game()

# ================================================================
# 6. START SCREEN
# ================================================================
if not st.session_state.game_started:
    st.write("You've just opened your own bridging loan company with **£100,000**. "
             "Every deal is a gamble. Grow your cash, or crash.")
    company_name = st.text_input("What is your company called?")
    if st.button("Open for business"):
        if company_name.strip():
            start_game(company_name.strip())
            st.rerun()
        else:
            st.warning("Please enter a company name first.")

# ================================================================
# 7. CRASH: CASH HIT £0 (can happen after any loss)
# ================================================================
elif st.session_state.game_over == "bust":
    if st.session_state.result_message:
        st.write(st.session_state.result_message)
    show_ending("bust")

# ================================================================
# 8. THE SCENES
# ================================================================
else:
    show_player_info()
    scene = get_current_scene()

    # ------------------------------------------------------------
    # SCENE 1 — INVESTOR PITCH (dice roll: bold wins on 5-6, safe on 3-6)
    # ------------------------------------------------------------
    if scene == "pitch":
        show_scene("🎤 Pitch to investors",
                   "A room of investors is waiting. Do you promise big returns or play it safe?")
        if not st.session_state.action_complete:
            bold_col, safe_col = st.columns(2)
            with bold_col:
                st.caption("Wins on a 5 or 6: +£150,000")
                if st.button("🔥 Bold pitch"):
                    roll = roll_dice()
                    if roll >= 5:
                        change_cash(150000)
                        add_item("Investor Backing")
                        set_result("good", f"🎲 You rolled {roll}. +£150,000 and Investor Backing!",
                                   "Investor pitch",
                                   "make a bold pitch",
                                   "The investors back the company with £150,000",
                                   "The investors love your confidence.")
                    else:
                        change_reputation(-1)
                        set_result("bad", f"🎲 You rolled {roll}. No investment, reputation -1.",
                                   "Investor pitch",
                                   "make a bold pitch",
                                   "The investors think the promises are too big and walk out. Reputation -1",
                                   "The investors laugh and walk out.")
            with safe_col:
                st.caption("Wins on a 3 or more: +£50,000")
                if st.button("🛡️ Safe pitch"):
                    roll = roll_dice()
                    if roll >= 3:
                        change_cash(50000)
                        set_result("good", f"🎲 You rolled {roll}. +£50,000.",
                                   "Investor pitch",
                                   "make a safe pitch",
                                   "The investors put in £50,000",
                                   "A steady pitch wins a small investment.")
                    else:
                        set_result("info", f"🎲 You rolled {roll}. No investment this time.",
                                   "Investor pitch",
                                   "make a safe pitch",
                                   "The investors are not convinced and invest nothing",
                                   "The investors aren't convinced.")
        else:
            show_result()
            show_continue_button()

    # ------------------------------------------------------------
    # SCENE 2 — BUILD YOUR TEAM (choose one item)
    # ------------------------------------------------------------
    elif scene == "team":
        show_scene("👥 Build your team",
                   "You can afford to hire one expert. Who do you bring in?")
        if not st.session_state.action_complete:
            lawyer_col, surveyor_col = st.columns(2)
            with lawyer_col:
                if st.button("⚖️ Hire a lawyer (£20,000)"):
                    change_cash(-20000)
                    add_item("Legal Team")
                    set_result("info", "You hire a lawyer. Legal Team added to your items.")
            with surveyor_col:
                if st.button("📐 Hire a surveyor (£15,000)"):
                    change_cash(-15000)
                    add_item("Valuation Report")
                    set_result("info", "You hire a surveyor. Valuation Report added to your items.")
        else:
            show_result()
            show_continue_button()

    # ------------------------------------------------------------
    # SCENE 3 — AUCTION BUYER (lower risk deal)
    # Dice roll: repaid on 3+ (+1 with Valuation Report)
    # ------------------------------------------------------------
    elif scene == "auction":
        show_scene("🏠 Deal: auction buyer",
                   "A buyer won a house at auction and needs £60,000 for six weeks.")
        if not st.session_state.action_complete:
            lend_col, pass_col = st.columns(2)
            with lend_col:
                st.caption("Repaid on a 3 or more: +£12,000")
                if st.session_state.cash < 60000:
                    st.warning("Not enough cash for this loan.")
                elif st.button("💷 Lend £60,000"):
                    run_deal(60000, 12000, 3, "Auction buyer deal")
            with pass_col:
                if st.button("🚫 Pass"):
                    st.session_state.deals_passed += 1
                    set_result("info", "You pass on the deal. Your cash stays safe.")
        else:
            show_result()
            show_continue_button()

    # ------------------------------------------------------------
    # SCENE 4 — RISKY DEVELOPER (high risk, high reward)
    # Dice roll: repaid on 5+ (+1 with Valuation Report). Legal Team recovers 70%.
    # ------------------------------------------------------------
    elif scene == "developer":
        show_scene("🏗️ Deal: risky developer",
                   "A developer wants £80,000 to finish some flats. Huge interest, huge risk.")
        if not st.session_state.action_complete:
            lend_col, pass_col = st.columns(2)
            with lend_col:
                st.caption("Repaid on a 5 or more: +£60,000")
                if st.session_state.cash < 80000:
                    st.warning("Not enough cash for this loan.")
                elif st.button("💷 Lend £80,000"):
                    run_deal(80000, 60000, 5, "Risky developer deal")
            with pass_col:
                if st.button("🚫 Pass"):
                    st.session_state.deals_passed += 1
                    set_result("info", "Too risky. You walk away.")
        else:
            show_result()
            show_continue_button()

    # ------------------------------------------------------------
    # SCENE 5 — SHADY CASH BUYER (the Legal Team changes what happens)
    # Taking the fee is remembered and leads to the "shut down" ending at year-end
    # ------------------------------------------------------------
    elif scene == "shady_buyer":
        show_scene("🕶️ Shady cash buyer",
                   "A buyer offers you a £40,000 fee for a quick loan, paid in cash. Their papers look odd.")
        if not st.session_state.action_complete:
            check_col, take_col = st.columns(2)
            with check_col:
                if st.button("🔍 Check the papers"):
                    if has_item("Legal Team"):
                        change_reputation(1)
                        st.session_state.reported_shady = True
                        set_result("good", "Your lawyer spots fake documents. You report it. Reputation +1.")
                    else:
                        set_result("info", "You can't tell if the papers are real, so you turn the deal down.")
            with take_col:
                if st.button("💰 Take the fee"):
                    change_cash(40000)
                    change_reputation(-2)
                    st.session_state.took_shady_fee = True
                    set_result("bad", "You take the cash. +£40,000, but people are talking. Reputation -2. "
                               "Will anyone check your books?")
        else:
            show_result()
            show_continue_button()

    # ------------------------------------------------------------
    # SCENE 6 — INTEREST RATE SHOCK
    # random.randint decides the loss: 1-2 lose £30k, 3-4 lose £15k, 5-6 no loss
    # ------------------------------------------------------------
    elif scene == "rate_shock":
        show_scene("📉 Interest rate shock",
                   "The Bank of England raises interest rates overnight. Some borrowers struggle to pay.")
        if not st.session_state.action_complete:
            if st.button("📊 See the damage"):
                shock = random.randint(1, 6)
                if shock <= 2:
                    loss = 30000
                elif shock <= 4:
                    loss = 15000
                else:
                    loss = 0
                if loss:
                    change_cash(-loss)
                    outcome = f"Borrowers miss payments and the company loses {money(loss)}"
                    set_result("bad", f"🎲 Shock level {shock}. -{money(loss)}.",
                               "Interest rate shock",
                               "check the loan book",
                               outcome,
                               "Phones ring all morning with borrowers who can't pay.")
                else:
                    set_result("good", f"🎲 Shock level {shock}. No losses!",
                               "Interest rate shock",
                               "check the loan book",
                               "Every borrower keeps paying, so the company loses nothing",
                               "Your borrowers hold steady. Lucky.")
        else:
            show_result()
            show_continue_button()

    # ------------------------------------------------------------
    # SCENE 7 — YEAR-END ACCOUNTS (picks one of the endings)
    # ------------------------------------------------------------
    elif scene == "year_end":
        show_scene("📒 Year-end accounts",
                   f"The year is over and the auditors arrive to check {st.session_state.company}'s books.")
        show_ending(choose_year_end_ending())
