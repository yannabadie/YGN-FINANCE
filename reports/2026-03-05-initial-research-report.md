# YGN-FINANCE — Rapport Initial de Recherche
## Agents Autonomes en Finance — Etat de l'Art Mars 2026

**Date**: 5 mars 2026
**Auteur**: YGN-FINANCE Pipeline (Yann Abadie)

---

## 1. Vue d'ensemble

L'intelligence artificielle agentique en finance connait une acceleration sans precedent en 2025-2026. Les agents autonomes ne sont plus des concepts theoriques : Goldman Sachs deploie Claude Opus 4.6 d'Anthropic pour automatiser la comptabilite de $2.5T d'actifs, McKinsey projette des gains de productivite de 200-2000% en KYC/AML, et des frameworks open-source comme FinRobot et TradingAgents atteignent leur maturite.

---

## 2. Par Domaine

### 2.1 Trading & Market Making

**Projets cles :**
- **FinRL** (AI4Finance) — RL profond pour trading quantitatif (stocks, crypto, portfolio). 10K+ stars GitHub.
- **FinGPT** — LLM open-source pour la finance avec pipelines de donnees temps-reel.
- **TradingAgents** (v0.2.0, fev 2026) — Framework multi-agents mirrorant les desks de trading reels. Support GPT-5.x, Gemini 3.x, Claude 4.x, Grok 4.x.
- **FinAgent** — Agent multimodal integrant donnees textuelles et visuelles du marche.
- **TradingGPT** — Multi-agents avec profils de risque differents collaborant sur l'analyse de marche.

**Modeles HuggingFace :**
- `Adilbai/stock-trading-rl-agent` — 154 downloads, PPO-based (trending)
- `mrzlab630/lora-alpaca-trading-candles` — LoRA adapter pour analyse de bougies
- `AdityaaXD/Multi-Agent_RL_Trading_System_Models` — DQN, PPO, A2C

**Tendances :** Multi-agent > single agent. LLMs pour l'analyse, RL pour l'execution.

### 2.2 Risk & Compliance

**Projets cles :**
- **Goldman Sachs + Anthropic** — Agents Claude pour le client vetting et onboarding. 30% plus rapide.
- **AML-Agent** — GNN sur reseaux de transactions pour detection AML.
- **RegNLP** — NLP pour compliance reglementaire automatisee.

**Reglementation :**
- **FSB (oct 2025)** — Rapport sur les vulnerabilites AI en finance, risques de concentration sur peu de fournisseurs.
- **ESMA/MiFID II** — Guidance pour les firmes utilisant l'AI dans les services d'investissement.
- **EU AI Act** — Classification des systemes AI financiers comme "high-risk".

**Tendances :** Agentic AI pour KYC/AML devient mainstream en 2026. 20+ agents supervises par analyste humain.

### 2.3 Advisory & Wealth Management

**Projets cles :**
- **WealthGPT** — Multi-agents pour gestion de patrimoine autonome (analyse + profiling client + optimisation).
- **FinMem** — Agent LLM avec memoire en couches pour advisory personnalise.
- **FinGPT** — Composante robo-advisory integree.

**Modeles HuggingFace :**
- `Finance-Agentic-AI/Financial-Advisory-Clients` — Dataset de clients pour agents advisors
- `Finance-Agentic-AI/Financial-Reports` — Bilans et P&L pour agents d'analyse

### 2.4 DeFi & Payments

**Projets cles :**
- **DeFi Agents** — RL pour yield farming autonome et arbitrage cross-protocol.
- **CBDC + AI Agents** — Analyse de l'intersection argent programmable / agents autonomes.

**Datasets :**
- `spectrallabs/credit-scoring-training-dataset` — Donnees DeFi (Aave v2, Compound v2)
- `gunahkarcasper/defi-risk-management-metrics` — Metriques de risque DeFi

### 2.5 Data & NLP Finance

**Modeles dominants :**
- **ProsusAI/finbert** — 6M downloads, leader inconteste du sentiment financier.
- **BloombergGPT** — 50B params, entraine sur donnees Bloomberg proprietaires.
- **bardsai/finance-sentiment-*-base** — Sentiment multi-langues (FR, ES, DE, ZH, JA, PL, KO).

**Benchmarks :**
- **FinBench** — 23 taches financieres pour evaluer les LLMs.
- **FinanceBench** — QA sur filings SEC et earnings reports.

### 2.6 Credit & Insurance

**Projets cles :**
- **LLM-Based Credit Scoring** — LLMs sur donnees non-structurees (social media, news) pour scoring.
- **InsurGPT** — Multi-agents pour le traitement de sinistres bout-en-bout.

---

## 3. Acteurs Majeurs

| Acteur | Type | Focus |
|--------|------|-------|
| **AI4Finance Foundation** | Open-source | FinRL, FinGPT, FinRobot — stack complet |
| **Goldman Sachs + Anthropic** | Enterprise | Agents Claude pour back-office ($2.5T AuS) |
| **TauricResearch** | Open-source | TradingAgents — multi-agent trading desk |
| **ProsusAI** | Modele | FinBERT — NLP financier (6M downloads) |
| **Bloomberg** | Proprietaire | BloombergGPT — LLM finance 50B |
| **Napier AI** | SaaS | Plateforme AML agentic |
| **Sumsub** | SaaS | KYC/AML automation avec AI |

---

## 4. Defis & Risques

### Techniques
- **Hallucinations financieres** — LLMs generant des donnees financieres incorrectes
- **Latence** — Les LLMs sont trop lents pour le HFT (ms vs secondes)
- **Data staleness** — Modeles entraines sur donnees historiques, marches en temps reel

### Securite
- **Prompt injection** — #1 OWASP 2025, 84%+ success rate sur agents
- **Model poisoning** — Corruption des donnees d'entrainement financieres
- **Agent Security Bench** — ICLR 2025 benchmark pour securite des agents

### Reglementaires
- **FSB** — Concentration sur peu de fournisseurs AI = risque systemique
- **ESMA** — Obligations MiFID II pour les firmes utilisant l'AI
- **EU AI Act** — Systemes financiers AI = "high-risk" avec obligations de transparence

---

## 5. Sources dans la Base (24 seedees)

| Score | Domaines | Sources |
|-------|----------|---------|
| 10 | multi | FinGPT, FinRL, BloombergGPT, Survey LLMs Finance |
| 9 | trading | FinAgent, FinRobot, TradingGPT, FinBERT, WealthGPT |
| 8 | risk/compliance | AML-Agent, RegNLP, Risk Management LLMs, DeFi Agents |
| 7 | defi/payments | Dexalot, CBDC+AI, CAMEL |

---

## 6. Prochaines Actions

1. **Lancer le pipeline automatique** — Activer le scheduler pour scraping continu
2. **Alimenter NotebookLM** — Pousser les 24 sources vers les 6 notebooks
3. **Ajouter des sources RSS** — a16z, Sequoia, fintech blogs
4. **Monitorer TradingAgents v0.2** — Framework le plus prometteur pour multi-agent trading
5. **Suivre Goldman+Anthropic** — Premier deploiement enterprise a cette echelle
