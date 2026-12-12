# Coach note: assistance evaluation

One page. Keep it with the laptop.

## What the thumbs mean

Every answer can end with **“Did this help?”** and two buttons: **Helped me** / **Not quite**. That is the only question. A thumb is not a test score, and it is not a judgement of the child. It tells you an answer landed or did not.

- The child can change the thumb or clear it.
- You see *which button was pressed*, never the child's name.
- Thumbs work offline and apply immediately.

## What to turn on

**Off is the default.** Nothing is recorded until you turn it on.

1. Entry screen → coach gear → PIN.
2. **Evaluation capture** → tick **Capture assistance runs** → **Save**.
3. Leave **Also store redacted answer text** off unless you are doing a text review. Redaction lowers risk; it does not make text anonymous.
4. **Use defaults** undoes your change.

Traces stay on this laptop for 30 days, then age out. Turning capture off does not delete anything.

## Your codes

The coach PIN starts as **`coach-me`** and the team code starts as **`change-me`**. Change both before a club session:

1. Same coach panel → **Sign-in codes**.
2. Enter the **current coach PIN**, then a new team code and/or new coach PIN.
3. **Change codes**.

Changing the team code signs out every child; they must enter the new code. Changing the coach PIN signs out other coach browsers and keeps this one signed in. There is no self-service reset for children — only you can change these codes.

## What to review

Open **Open evaluation** from the same panel. Ten minutes is enough.

1. **Review queue** is ordered for you: errors, provider failures, down votes, low-confidence answers, then a small sample. Oldest first.
2. Pick a card. Check the question, the answer preview (if text was captured), the latency, and the child's thumb.
3. Score **accuracy** 0–2 and **relevancy** 0–2. Pick **one reason** tag.
4. **Save review**. It does not jump to the next card — press **Next in queue** when you are ready.
5. **Skip** when you cannot judge, but choose a reason.

Aim to clear the queue once a week. If it is growing faster than you can review, turn capture off and tell the engineer.

## Never type a child's name

Do not type names, addresses, phone numbers, or school details into any question, note, or project description. Redaction catches some patterns; it cannot catch everything. If a name slips in, delete that run from the inspector and tell the engineer.

## When to switch off

Turn capture off immediately if:

- a child's name or personal detail appears in an answer or a trace;
- assistance feels slower or fails more often with capture on;
- the coach panel shows **On, writer unhealthy** and a full disk or permission error;
- you are not going to review the queue.

Off is always safe: children keep getting help, thumbs disappear, and existing traces stay until deleted.

## Export and replay

Monthly, or before a release:

1. Export from the coach tools, or run `python scripts/export_assistance_dataset.py`.
2. Check the printed record count and hash.
3. Run `python scripts/replay_assistance.py --dataset <path>` and read the report.

Exports are deliberate. They are not uploaded anywhere, and you delete old ones on purpose.

## If something looks wrong

Check `GET /api/health` → `capture`. If it says `healthy: false`, toggle capture off and on once. If it stays unhealthy, stop and call the engineer. Assistance itself does not depend on capture.
