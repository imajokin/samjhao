# Samjhao

A voice tutor that listens.

Build for Bharat (India Runs on Voice), Round 2 · Theme: Inclusive education
Shubham Singh · Builder #1621 · solo entry

- Live demo: https://samjhao.14061406.xyz
- Code: https://github.com/imajokin/samjhao
- Video: https://youtu.be/lLmkP5Le6P8

## Summary

> Most learning apps talk and the student listens. Samjhao does the opposite: the student explains, and Samjhao listens.

- **Problem.** Students memorise answers without understanding them, and nobody notices until the exam.
- **Solution.** The student explains a topic aloud in their own language. Samjhao finds the part that is wrong or missing and asks about it. It gives hints, not answers.
- **Who.** About 8.5 crore students in Classes 8 to 12 in India, most of whom think in their home language and study from English textbooks.
- **Today.** A working prototype, live on a public link, in five languages: Hindi, English, Punjabi, Telugu and Kannada.
- **Cost.** About $0.10 to $0.20 of language-model use and about ₹4 to ₹5 of speech per session, measured on real sessions.

## The problem

**A student can recite the answer and still not understand it.**

- A written test shows only the final answer, not the thinking behind it.
- The fastest way to check understanding is to ask someone to explain the idea in their own words.
- A teacher with a full classroom cannot do that for every student.
- Many parents cannot help with the subject, or with the English it is taught in.
- So the gap stays hidden until the exam, when it is too late to fix.

## The solution

**"Samjhao" is Hindi for "explain it to me".**

1. The student picks their class, taps the mic, names a topic and explains it aloud.
2. Samjhao listens and finds the part that was wrong or skipped.
3. It asks at most three short questions, starting with any point the student got wrong. It never gives the answer straight away.
4. If the student is stuck, they get a gentle hint, then a stronger one with an everyday example. Only then does Samjhao explain that point.
5. At the end the student gets the full explanation with a diagram, and sees which points they explained on their own and which needed help.

## Why it has to be voice

**Explaining aloud is the task itself.**

- Students type slowly, typing an Indian language on a phone is hard, and typed answers get copied from the book.
- A spoken explanation shows the skipped steps and the half-understood words.
- Students think in their home language and switch to English for technical words. Speaking lets them do both in one sentence.
- Samjhao accepts any mix of the student's language and English, and replies the same way.

## What makes it different

**It checks understanding. It does not hand out answers.**

- **Not a quiz.** A quiz asks fixed questions. Samjhao's questions come from what this student just said.
- **Not a chatbot tutor.** A chatbot explains when asked. Samjhao makes the student do the explaining, which is where learning happens.
- **It talks like a teacher.** Every reply is a natural response to the student's own words, in their language.
- **It is honest about effort.** A point counts as "explained on your own" only if no hint was needed, and only if the words can be traced to what the student actually said.
- **The student stays in control.** They are told how many questions there are, and can jump to the full explanation at any time.

## Who it is for, and how many

**About 8.5 crore students in Classes 8 to 12.**

| Group | Students | Source |
|---|---|---|
| Classes 9 and 10 | 3.72 crore | UDISE+ 2024-25 |
| Classes 11 and 12 | 2.76 crore | UDISE+ 2024-25 |
| Class 8 | about 2 crore | Our estimate: one third of the 6.37 crore in Classes 6 to 8 |

- First users: school students in Hindi-speaking states, in small towns and cities.
- Also useful to college students and adults who want to check whether they really understand something. We have no verified number for these groups, so we do not count them.
- Any subject, any concept: science, maths, economics, civics.

Figures as reported in an analysis of UDISE+ 2024-25 data (educationforallinindia.com, 22 Feb 2026).

## What is built and working today

**One full flow, end to end, by voice, on a public link.**

- A whole session can be completed by speaking, on a phone. It was used on an iPhone and an Android phone.
- Four people have each completed a full session on their own: one each in Punjabi, Telugu, English and Hindi.
- The app starts with one command (`docker compose up`) and shows a clear "keys are not set" screen when no keys are present.
- Judging was tested against explanations with a known mistake in each. The model we chose caught the mistake in 14 of 14 runs and approved a fully correct explanation in 2 of 2.
- We compared several models before choosing. A cheaper one accepted "the sun goes around the Earth" in 7 of 8 runs, so we rejected it.
- 82 automated checks (the rules of the conversation, the server, and the no-keys start) run without any keys.
- No login. Nothing a student says is saved.

## What it depends on

| What | Used for | If it gets costly or stops |
|---|---|---|
| Sarvam (speech-to-text and text-to-speech) | Hearing the student and speaking the replies | Speech sits behind one small part of the code and can be swapped. A text box keeps the app usable if speech is down. |
| OpenRouter, with Claude Sonnet 5.5 | Judging the explanation and writing each reply | The model is one setting. OpenRouter lets us change it without changing code. |
| One small server (Docker) | Running the app | Any host that runs a container. No database to move. |

- **Measured cost per session:** about $0.10 to $0.20 for the language model (two long sessions of 7 and 9 turns cost $0.19 and $0.17), and about ₹4 to ₹5 for speech (roughly two minutes of listening and 900 to 1,400 characters spoken).
- **Limits already in place:** a daily cap on paid model calls, a daily request cap, a per-visitor limit, and a spending limit on the model key.

## Risks, stated honestly

- **The tutor can judge wrongly.** It may mishear a student, or misread an explanation. This is the main risk.
  - It always shows the student what it heard, with a button to say it again.
  - A doubtful word is checked first: "did you say X or Y?"
  - Credit is given only when the student's own words support it.
  - We keep a set of explanations with known mistakes and re-run the judge on them when its instructions change.
- **Replies take time.** A reply usually comes 10 to 15 seconds after the student stops speaking, and at times takes up to 20. The screen says what Samjhao is doing while they wait.
- **Diagrams are drawn by the model** and can be imperfect. Each one carries a note saying so.
- **Three of the five languages need work.** Our Punjabi and Telugu testers said the explanations read too much like a translation. Making them sound natural is the next fix. Kannada has not yet been checked by a native speaker.

## Launch plan

**Start narrow: school students in Hindi-speaking states.**

- **Reach.** Teachers and tuition centres share one link on WhatsApp. There is nothing to install and no sign-up.
- **Pilot.** 200 students across four schools.
- **First-year goal.** 1 lakh regular users.
- **What we will measure** (our own targets, not industry benchmarks):
  - 60% of topics that needed a hint are explained without a hint a week later.
  - 40% of students are still using it three evenings a week in week four.
- **Next versions.** A hand-picked video for each topic and class; key points checked by teachers for the most common topics; eight to ten Indian languages.

## Try it

**https://samjhao.14061406.xyz**

- Open it in Chrome on a phone or a laptop and allow the microphone.
- Pick a class, tap the mic, name a topic and explain it in your own words.
- Code: https://github.com/imajokin/samjhao
- Video: https://youtu.be/lLmkP5Le6P8

Built between 27 and 30 November 2026.
