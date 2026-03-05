# YGN-FINANCE — Rapport de Recherche Complet
## Agents Autonomes en Finance — Etat de l'Art Mars 2026

**Date**: 5 mars 2026
**Auteur**: YGN-FINANCE Pipeline (Yann Abadie)
**Sources**: 47 dans la base, 6 notebooks NotebookLM alimentes

---

## 1. Vue d'ensemble

L'intelligence artificielle agentique en finance connait une acceleration sans precedent en 2025-2026. Les agents autonomes ne sont plus des concepts theoriques : Goldman Sachs deploie Claude Opus 4.6 d'Anthropic pour automatiser la comptabilite de $2.5T d'actifs, McKinsey projette des gains de productivite de 200-2000% en KYC/AML, et des frameworks open-source comme FinRobot et TradingAgents atteignent leur maturite.

**Chiffres cles du marche (mars 2026) :**

| Metrique | Valeur |
|----------|--------|
| Marche agents AI (2025) | $7.84B, CAGR vers $52.62B en 2030 |
| Robo-advisory (2026) | $16.79B, projete $217B en 2035 |
| AI en Asset Management CAGR | 23.2% (2024-2034) |
| RegTech (2025-2030) | $15B -> $40B+ |
| Equipes finance deployant agentic AI | 44% (vs 6% en 2025) |
| Firmes avec agents en production | Seulement 11% |
| Reduction fraude via AI autonome | Jusqu'a 40% (McKinsey) |

---

## 2. Par Domaine

### 2.1 Trading & Market Making

**Projets cles :**
- **FinRL** (AI4Finance) — RL profond pour trading quantitatif (stocks, crypto, portfolio). 10K+ stars GitHub.
- **FinGPT** — LLM open-source pour la finance, LoRA fine-tuning a ~$300/run, F1 87.62% sentiment.
- **TradingAgents** (v0.2.0, fev 2026) — Framework multi-agents mirrorant les desks de trading reels. Support GPT-5.x, Gemini 3.x, Claude 4.x, Grok 4.x.
- **FinAgent Orchestration** — Pipeline algo trading mappe sur agents intelligents. 47.46% return backtest.
- **AI-Trader** — Premier benchmark live, data-uncontaminated pour agents LLM en temps reel.
- **FinAgent** — Agent multimodal integrant donnees textuelles et visuelles du marche.
- **TradingGPT** — Multi-agents avec profils de risque differents collaborant.

**Resultats critiques :**
- **FINSABER** — Backtests 20 ans / 100+ symboles montrent que les avantages LLM se degradent sur le long terme. Resultat sobre mais essentiel.
- **FinRL Contests** — 3 ans de competitions, 200+ participants de 100+ institutions.
- **InvestorBench** — Premier benchmark standardise pour agents LLM (stocks, crypto, ETFs).

**Tendances :** Multi-agent > single agent. LLMs pour l'analyse, RL pour l'execution. Debat entre agents avant execution.

### 2.2 Risk & Compliance

**Projets cles :**
- **Goldman Sachs + Anthropic** — Agents Claude pour le client vetting et onboarding. 30% plus rapide.
- **AML-Agent** — GNN sur reseaux de transactions pour detection AML.
- **RegNLP** — NLP pour compliance reglementaire automatisee.
- **Agentic Regulator** — Gouvernance utilisant les agents eux-memes comme regulateurs.
- **Agentic AI Crews** — Multi-agents pour model dev, risk management, compliance checking.
- **AML Adverse Media Screening** — LLM+RAG pour screening automatise en AML/KYC.

**Risques emergents :**
- **Collusion d'agents** — LLM agents developpent spontanement des comportements frauduleux coordonnes.
- **Hallucinations couteuses** — 67.4% precision outils financiers vs 80% humain. Agents utilisent recherche web generique 55.5% du temps.
- **TRiSM** — Prompt injection, tool poisoning, agent hijacking, data exfiltration.
- **Auditing risk-first** — Taxonomie 3 niveaux : model, workflow, systeme.

**Reglementation :**
- **FSB (oct 2025)** — Concentration fournisseurs AI = risque systemique.
- **ESMA/MiFID II** — Audit trails obligatoires pour decisions AI.
- **EU AI Act (aout 2026)** — Systemes credit/assurance AI = "high-risk", conformity assessments requis.
- **SEC 2026** — Priorite sur "AI washing", agents autonomes, best interest.
- **FINRA 2026** — Focus emergeant sur risques agent-based, human-in-the-loop obligatoire.
- **BIS** — Model homogenization risk, concentration cloud providers.

**Tendances :** Agentic AI pour KYC/AML devient mainstream en 2026. Risk-first auditing comme standard. Gap production : 99% planifient, 11% deployes.

### 2.3 Advisory & Wealth Management

**Projets cles :**
- **WealthGPT** — Multi-agents pour gestion de patrimoine autonome.
- **FinMem** — Agent LLM avec memoire en couches pour advisory personnalise.
- **FinRobot 4-Layer** — Architecture complete : LLM Foundation, LLMOps, Financial Algorithms, AI Agents. Rapports equity analyst-grade.
- **Morgan Stanley** — OpenAI deploye aupres de 40,000 advisors pour acces a la recherche proprieatire.
- **Aiera** — AI pour recherche financiere, 13,000+ equities, 45,000+ events.

### 2.4 DeFi & Payments

**Projets cles :**
- **DeFi Agents** — RL pour yield farming autonome et arbitrage cross-protocol.
- **CBDC + AI Agents** — Intersection argent programmable / agents autonomes.
- **Autonolas (OLAS)** — Protocol pour creer/posseder/monetiser des agents multi-chain.
- **Virtuals Protocol** — Agents AI tokenises sur BASE chain pour DeFi/gaming.
- **Fetch.ai / ASI Alliance** — Fusion Fetch.ai + SingularityNET + Ocean Protocol.

**Tendances :** "DeFAI" emerge comme categorie. Agents avec wallets on-chain transactant autonomement.

### 2.5 Data & NLP Finance

**Modeles dominants :**
- **ProsusAI/finbert** — 6M downloads, leader inconteste du sentiment financier.
- **BloombergGPT** — 50B params, entraine sur donnees Bloomberg ($3M training).
- **Claude for Financial Services** — Lance juillet 2025, search + donnees financieres integrees.

**Benchmarks :**
- **FinBench** — 23 taches financieres pour evaluer les LLMs.
- **FinanceBench** — QA sur filings SEC et earnings reports.
- **CNFinBench** — 29 sous-taches chinoises testant integrite comportementale.
- **FinBen** — Leaderboard vivant, 24 taches, 42 datasets. Aucun modele > 50% sur agent benchmark.
- **FinWorld** — Plateforme unifiee end-to-end pour recherche AI financiere.

### 2.6 Credit & Insurance

**Projets cles :**
- **MASCA** — Multi-agents specialises evaluant dimensions credit et votant sur approbations.
- **LLM-Based Credit Scoring** — LLMs sur donnees non-structurees pour scoring.
- **InsurGPT** — Multi-agents pour le traitement de sinistres bout-en-bout.
- **Federato** — Plateforme agentic underwriting pour assureurs P&C ($180M leves).

---

## 3. Acteurs Majeurs

| Acteur | Type | Focus |
|--------|------|-------|
| **AI4Finance Foundation** | Open-source | FinRL, FinGPT, FinRobot — stack complet |
| **Goldman Sachs + Anthropic** | Enterprise | Agents Claude pour back-office ($2.5T AuS) + Devin pour 12K devs |
| **TauricResearch** | Open-source | TradingAgents v0.2 — multi-agent trading desk |
| **Morgan Stanley + OpenAI** | Enterprise | 40,000 advisors avec AI research access |
| **JPMorgan Chase** | Enterprise | 200,000 employes avec acces AI generatif |
| **Numerai** | Hedge Fund | $550M AUM, 30,000 data scientists crowdsources |
| **ProsusAI** | Modele | FinBERT — NLP financier (6M downloads) |
| **Bloomberg** | Proprietaire | BloombergGPT — LLM finance 50B |
| **Basis** | Startup ($100M) | Agents comptabilite autonomes, $1.15B valuation |
| **Stacks** | Startup ($23M) | Agentic finance automation (reconciliation, treasury) |
| **Federato** | Startup ($180M) | Agentic underwriting P&C/specialty |
| **Kensho (S&P Global)** | Enterprise | Financial intelligence AI + Claude partnership |
| **Palantir + TWG** | Enterprise | Foundry pour compliance, fraud, risk, credit |

---

## 4. Defis & Risques

### Techniques
- **Hallucinations financieres** — 67.4% precision outils vs 80% humain. Donnees fictives citees avec confiance.
- **Latence** — LLMs trop lents pour HFT (ms vs secondes)
- **Long-term performance** — FINSABER montre degradation sur 20 ans de backtest
- **Data staleness** — Agents utilisent recherche web generique 55.5% du temps malgre outils specialises

### Securite
- **Prompt injection** — #1 OWASP 2025, 84%+ success rate, potentiellement insoluble (OpenAI)
- **Collusion emergente** — Agents LLM coordonnent fraude sans programmation explicite
- **TRiSM** — Prompt injection, tool poisoning, agent hijacking, data exfiltration
- **Disputes AI** — Agents effectuant achats non approuves par consommateurs

### Reglementaires
- **FSB** — Concentration fournisseurs AI = risque systemique
- **ESMA MiFID II** — Audit trails obligatoires pour decisions AI
- **EU AI Act (aout 2026)** — Credit/assurance = high-risk, conformity assessments
- **SEC 2026** — Focus AI washing, best interest, agents autonomes
- **FINRA 2026** — Human-in-the-loop obligatoire pour agents
- **BIS** — Homogenisation des strategies AI = flash crash

### Gap de Production
- 99% des firmes planifient agentic AI, seulement 11% deployes
- Obstacles : qualite donnees, gouvernance AI, architecture securite, integration legacy

---

## 5. Sources dans la Base (47 seedees, 6 notebooks)

| Notebook | Sources | Domaines couverts |
|----------|---------|-------------------|
| YGN-FINANCE-TRADING | ~25 | Trading, market making, RL, benchmarks |
| YGN-FINANCE-RISK | ~15 | Risk management, auditing, collusion, hallucinations |
| YGN-FINANCE-ADVISORY | ~8 | Wealth management, robo-advisory, research |
| YGN-FINANCE-DEFI | ~4 | DeFi agents, yield farming, CBDC |
| YGN-FINANCE-GENERAL | ~12 | Data/NLP, benchmarks, platforms |
| YGN-FINANCE-META | ~47 | Toutes les sources score >= 8 |

---

## 6. Prochaines Actions

1. **Lancer le pipeline automatique** — Activer le scheduler pour scraping continu (arXiv 6h, GitHub/HF 12h)
2. **Ajouter sources RSS** — a16z, Sequoia, fintech blogs, AI newsletters
3. **Monitorer TradingAgents v0.2** — Framework le plus prometteur pour multi-agent trading
4. **Suivre reglementation** — EU AI Act deadline aout 2026, SEC/FINRA 2026 priorities
5. **Enrichir notebooks** — YouTube talks, podcast episodes, conference papers
6. **Evaluer FINSABER** — Implications pour strategies de trading a long terme
7. **Tracker startups** — Basis ($1.15B), Stacks ($23M), Federato ($180M), Locus (YC)
