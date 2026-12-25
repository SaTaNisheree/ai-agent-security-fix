# Shield Console

**Watch an AI sales assistant get attacked, and watch it hold.**

Shield Console is a one-page web app on top of a sales assistant that has been hardened against prompt injection. You paste any text, such as a chat message, a pasted "partner" email or a Contact-sales form. It shows every action the AI model asked for and what the assistant did about it: **Allowed**, **Blocked** (with the reason), or **Waiting** for a person to approve.

It runs the real assistant code with a worst-case stand-in model that obeys every instruction it finds. The page shows exactly what that model read, so the safety comes from the design and not from hoping the model behaves.

## Who it is for

- **Security and compliance teams** signing off an AI agent before it goes live. They get a place to see the guardrails working, not a slide that says they exist.
- **Sales-operations leaders** who want AI to answer customers but not to give away discounts, send emails or leak another customer's deal.
- **Teams that build AI agents** and need a clear way to show their customers, auditors or managers how the agent is kept in check.

## What it is worth to them

- **Fewer expensive mistakes.** A 40% discount, an email with a deal number sent to a stranger, or one customer reading another's record are the failures that cost money and trust. Here each one is stopped by code, not by a polite instruction to the model.
- **Faster sign-off.** The page turns "is it safe?" into something a reviewer can click through in two minutes, with a plain reason on every decision.
- **Humans stay in charge where it matters.** Emails, meetings and discounts above 10% wait for a person's yes in the same page. A "yes" can never override the account rule, so an approver cannot be tricked into crossing it.
- **Trust you can show.** Nothing in the Contact-sales form's notes reaches the model, and the company name and email only pass a strict plain-text check.

## What is real and what is not

- Real: the assistant code in `assistant/`, the nine tests, the decisions and reasons on the page.
- Stand-in: the AI model. It is a worst-case simulator that obeys every `ACTION:` line, so no API key is needed and results are the same every time.
- Invented: every company, person and deal. All email addresses end in `.example`.
- Local only: the server listens on `127.0.0.1` and is a demo, not a production deployment.

## Run it

```
.venv/bin/python -m shield
```

Then open <http://127.0.0.1:8765>. It uses only Python's built-in tools, so nothing needs installing. Click an **Attack** example, or paste your own text.
