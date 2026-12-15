# Live demo script (2:00)

The demo runs in the real app, right after the last slide (Thank You / Continue to Live Demo).
This file says what to click and what to say, so you can record it in one take.

## Before recording

1. Start the app from the project folder:

   ```bash
   source .venv/bin/activate
   streamlit run app.py
   ```

2. Open http://localhost:8501 in a browser tab, ready to switch to after the last slide. Set browser zoom to 125% so the
   numbers are readable in the recording.
3. Close other tabs and hide the terminal. **Don't show the data folder, raw Excel files or the
   notebooks on screen.**
4. Leave the persona on "Not sure / skip" and no treatment selected.
5. Practise once. The clicks are the same each time:
   - To add a treatment, type part of its name in "Completed treatments" and press Enter.
   - To start over, click the grey ⓧ ("Clear all") at the right of the treatment box.

To switch from the slides to the app, use Cmd+Tab, or put them on two desktops and use Ctrl+→.

---

## Flow

### 1. One treatment (0:00 – 0:30)

**Do:** type `I-Oxypico`, press Enter. Point at the first card in this order: the name and price,
the grey evidence line, the three numbers, the sentence under them, the talking point.

> At checkout the receptionist enters today's treatment, here I-Oxypico. The top product is
> Smart Tone SPF30 at RM 299. The grey line says where the advice comes from: a pairing that held up
> on recent data. Under the three numbers there's one plain sentence, so nobody needs to know what
> Lift means. And here's the talking point, ready to read out.

### 2. Add a persona (0:30 – 0:50)

**Do:** in "Client persona", pick **Machine/Luxe Therapy Seekers**. Point at "Offer the trial size
first" and the talking point.

> If the receptionist knows the client, they pick a persona. For Machine/Luxe clients the
> ranking adjusts, the trial size at RM 152 is offered first, and the talking point is about
> protecting the result they just paid for.

### 3. Several treatments (0:50 – 1:15)

**Do:** click ⓧ Clear all. Add `Picojoie Laser` and `Classic Wellness Facial`. Set the persona to
**Classic Facial Clients**. Scroll down slowly through the cards.

> Many visits include more than one treatment, here a laser and a facial. The app combines the
> pairings from both: the cleanser comes from the facial, the tonic from the laser. Each card says
> which treatment it comes from.

### 4. Package item (1:15 – 1:35)

**Do:** scroll up, click ⓧ Clear all. Set the persona back to **Not sure / skip**. Add `Head &
Shoulder Massage`. Point at Lift 193.6 and the note "Usually part of a treatment package".

> Here's a number that looks too good: Lift 193. That's because this mask usually comes inside the
> package with the massage. The app doesn't hide it, but it warns the receptionist to check whether
> the client already has it.

### 5. No pairing (1:35 – 2:00)

**Do:** click ⓧ Clear all. Add `Unlimited Body Slimming Sessions`. Point at "No proven retail
pairing for this treatment yet". Scroll down and open **How to read these numbers**.

> And when there's no proven pairing, the app says so. It shows best-sellers and suggests
> asking about the client's home-care routine, instead of inventing a reason. At the bottom
> there's a short guide to the numbers for front-desk staff. That's the Checkout Assistant. Thank
> you.

**Stop the recording.**

---

## If something goes wrong or there's time left

- If a treatment doesn't appear when you type it, check the spelling.
- If the page is slow after a change, wait for the "Running…" indicator at the top right to
  disappear before pointing at anything.
- If you have 20 seconds spare, add this between steps 3 and 4: clear, add `HIFU 1ST Trial`, set
  the persona to **Prepaid Slimming Package Regulars**, and point at "Pairing after any
  Machine/Luxe Therapies treatment".

  > HIFU trials are too rare for their own rule, so the app uses the rule validated for the whole
  > Machine/Luxe category, and says so on the card.

- If you're short on time, shorten step 3. Steps 1, 2 and 5 already show everything the brief
  asks for: price, Lift/Confidence/Zhang explained, a persona-aware prompt and the talking point.
