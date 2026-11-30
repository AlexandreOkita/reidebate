# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Static HTML/CSS generated in Python (`scripts/gerar_site.py`, code in `reidebate/site/`) from the YAML and JSON files in `data/`, published on GitHub Pages. No server, no database. Confirmed by the user on 2026-11-30.

## Users

People who follow Brazilian political debates and podcasts on YouTube and arrive at the site from a shared link, usually on a phone. They want to know who debated better, and why. Confirmed by the user.

## Product Purpose

Rei do Debate ranks Brazilian political influencers by how well they debate. Each video is transcribed, then a language model scores every participant in six categories (retórica e clareza, veracidade factual, pertinência das respostas, qualidade argumentativa, engajamento com o oponente, civilidade e postura), from 0 to 10, citing the passages and timestamps behind each score. Success is a visitor finding out who leads and being able to check exactly why.

## Positioning

Every score is auditable: it comes with the quoted passage and the exact minute in the video, and the same method applies to every political camp. Confirmed by the user.

## Operating Context

- New videos and debaters are added as files in `data/` and the site is regenerated; the site must keep working as the number of videos and debaters grows.
- Visitors must be able to see the overall ranking, filter by a single influencer, and drill down to high granularity when needed (per video, per category, per round, per quoted passage). Confirmed by the user.
- Links into YouTube open the video at the cited minute.

## Capabilities and Constraints

- Scores are the average of two rounds: the model sees the transcript anonymized as "Debatedor 1" and "Debatedor 2", then again with the labels swapped. A gap above 1.5 points between rounds flags the score for human review.
- Fact-checking uses only the model's own knowledge, with no web search. This must be stated wherever fact-checks appear.
- Single-guest videos leave engajamento and civilidade unscored (not zero).
- Automatic transcription can mis-hear words or attribute a line to the wrong speaker.

## Brand Commitments

- Name: Rei do Debate.
- Political neutrality is binding: the site must avoid colors and symbols associated with parties or political camps in Brazil (PT/left red, the green-and-yellow of bolsonarismo, PSDB blue, party logos and emblems). Confirmed by the user.
- Voice: Brazilian Portuguese, plain and direct; scores are a starting point for discussion, not a verdict.

## Evidence on Hand

- One evaluated video so far: Inteligência Ltda. #1327, Kim Kataguiri × Jones Manoel (`data/avaliacoes/inteligencia-ltda-1327-kim-x-jones.json`).
- Two debaters: `data/debatedores/kim-kataguiri.yaml`, `data/debatedores/jones-manoel.yaml`.
- No photos, logos, testimonials, or press. Do not fabricate them.

## Product Principles

1. Show the evidence, not just the number: every score links to what was said and when.
2. Same method for everyone; the design never favors a camp.
3. Be honest about limits: unverified fact-checks, anonymization leaks, transcription errors.
4. Adding data must stay cheap: new files in `data/`, regenerate, done.
