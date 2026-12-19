<!-- markdownlint-disable MD041 MD033 -->
<div align="center">

<img src="assets/logo.png" alt="YumOver" width="420">

### Learning software engineering by building an app against food waste.

**[Try it at yumover.cloud.run](https://yumover.cloud.run)** (the app is in Italian)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Node.js](https://img.shields.io/badge/Node.js-Express-339933?logo=nodedotjs&logoColor=white)]()
[![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?logo=python&logoColor=white)]()
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql&logoColor=white)]()
[![Public MVP](https://img.shields.io/github/milestones/progress/H-Alin02/YumOver/6?label=public%20MVP)](https://github.com/H-Alin02/YumOver/milestone/6)
[![Last commit](https://img.shields.io/github/last-commit/H-Alin02/YumOver)]()

</div>

---

## What is YumOver?

YumOver is an app against food waste. You tell it what you have at home and it suggests something you can cook with it. Ok... you will say "it's just another recipe app, boooring". And for now, yes, it's mostly recipes. But my vision is to help people have a better relationship with food and notice how much of it they waste, starting small. The app should learn your habits over time and help you from there. One thing at a time though.

I'm building it on my own, mainly to learn a lot of new things. Software engineering, starting from my clumsy attempts at the frontend and going all the way back to the backend. Using AI in an app (at this stage it's mostly just Gemini behind the scenes adapting the recipes, but I have big plans in mind). Then CI/CD, Docker, deploying and whatever breaks next.

Great news: I want to ship an MVP very soon, and you can already try it... [it's online](https://yumover.cloud.run)! If something more comes out of it, even better. And if something goes wrong while you try it, tell me about it.

### What it does today

- Pick what you have at home from a list
- Get up to three recipes adapted to it, with the substitutions explained
- If it finds little, it asks if you also have something else

BE CAREFUL! It doesn't check allergens yet, so if you have an allergy read the ingredients before you cook.

### Where it's going

- Use first what is about to go bad
- A lot of recipes focused on avoiding waste, and new ways of preparing food. You will also learn a lot ;)
- Remember what you tend to waste
- Tips on shopping and storing food
- Maybe a phone app

---

## Tech Stack

| Layer | Technology | Why |
|---|---|---|
| **Frontend** | React + Vite + Tailwind | The web page, served by the gateway |
| **Gateway** | Node.js + Express | REST API, orchestration |
| **AI Worker** | Python + FastAPI | RAG recommendation engine |
| **Database** | PostgreSQL | Relational core for recipes/ingredients, with room to grow (JSONB, pgvector) without switching engines later |
| **Recipe retrieval** | Deterministic overlap (Jaccard, k=3) | Measured against embedding search: overlap won on every metric and was about a thousand times faster ([#25](https://github.com/H-Alin02/YumOver/issues/25)) |
| **LLM** | Gemini API | Adapts the retrieved recipe and explains substitutions |
| **Hosting** | Google Cloud Run + Neon | Two services on Cloud Run, the database on Neon |

### Architecture

Three parts. The **gateway** takes your request, pulls the recipes out of the database and hands them over. The **matcher** compares
your ingredients against every recipe it was given and keeps the three closest. If it finds fewer than three, the app
first asks whether you have something else at home.
Then **Gemini rewrites** those recipes for what you actually have and explains the swaps.
It never picks the recipes. It can only say that one doesn't work without what you are missing, and then you don't see it.

<p align="center">
  <img src="assets/ArchitectureDiagram.svg" alt="How YumOver works: a browser asks the Node.js gateway, which looks recipes up in PostgreSQL and passes them to a Python matcher; Gemini then rewrites the three closest. Dashed boxes mark what is planned and not built yet" width="820">
</p>

### What happens when you ask

One request, start to finish.

<p align="center">
  <img src="assets/FlowDiagram.svg" alt="Sequence of one request: you say what you have, the gateway loads the recipes, the matcher keeps the three closest, Gemini rewrites them, and you get three recipes plus what is missing from each" width="820">
</p>

---

## Learning Goals

What I am learning by building YumOver:

- System design and microservices architecture
- REST APIs with Node.js + Express
- Relational databases (PostgreSQL) and data modeling
- RAG pipeline (retrieval + LLM refinement)
- Retrieval strategies: deterministic matching vs. embeddings
- AI integration (Gemini API)
- Python + FastAPI for AI microservices
- DevOps: CI/CD, Docker, cloud deploy
- Web frontend with React
- Git branch strategy and code review

---

## License

MIT License. See [LICENSE](LICENSE) for more information.
