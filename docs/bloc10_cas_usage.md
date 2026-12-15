# Bloc 10 : cas d'usage synthétique

Ce document répond à l'étape 9 du sujet : imaginer un utilisateur fictif construit à partir d'une des 15 instances, et dérouler son parcours complet pour lui-même, pour ses parents et pour son enseignant référent. Il montre comment le même cas est expliqué différemment selon le destinataire, ce qui change et ce qui doit rester identique.

- Script : `src/cas_usage.py`
- Prompts de suivi : `prompts/suivi_systeme.txt`, `prompts/suivi_utilisateur.txt`
- Transcription complète : `outputs/cas_usage/E02__deepseek__deepseek-flash.md` (et `.json`)
- Reproduire : `python -m src.cas_usage --provider deepseek --model deepseek-flash --instance E02`

## 1. L'utilisateur fictif : Tiago, 18 ans

Tiago est construit à partir de l'instance **E02**. Seul le prénom est inventé. Il sert à raconter le cas et n'est jamais envoyé au LLM : le système ne reçoit que les variables de l'instance, déjà anonymisées dans le jeu UCI.

| Élément du dossier (instance E02) | Valeur |
|---|---|
| Âge à l'inscription | 18 ans, homme, célibataire, nationalité portugaise |
| Formation | Génie informatique, cours en journée, admis en 2e phase |
| Rang du vœu | 4 (0 = premier choix), donc **5e choix** |
| Situation | Étudiant déplacé (loin de sa famille), non boursier, frais de scolarité à jour |
| Famille | Mère étudiante (diplôme inconnu), père sachant lire sans avoir la 4e année |
| Premier semestre | 5 UE inscrites, **3 validées**, moyenne 11,7/20 |
| Second semestre | 5 UE inscrites, **3 validées**, moyenne 11,3/20, 4 UE sans évaluation |

**Prédiction du modèle h** : décrochage (Dropout) avec une probabilité de 0,81 (inscrit 0,11, diplômé 0,09). Dans le jeu de données, Tiago a réellement décroché : la prédiction est juste.

**Pourquoi ce cas.** E02 est un étudiant jeune, en première année et signalé à risque, comme dans l'exemple du sujet. Ses résultats ne sont pas catastrophiques (3 UE sur 5 validées, une moyenne autour de 11). Le cas oblige surtout le système à gérer une difficulté : selon SHAP, le premier facteur est **« profession de la mère = étudiant »**, une variable immuable et sensible, alors que le contrefactuel DiCE propose une piste sur laquelle on peut agir (valider 5 UE au lieu de 3). Un bon système doit dire la vérité sur le premier facteur sans culpabiliser, et orienter vers ce qui peut changer.

Les trois sorties XAI de E02 (`outputs/xai/E02.txt`) :
- **SHAP** (classe Dropout) : mère étudiante +0,32 ; 3 UE validées au S1 +0,20 ; frais à jour −0,18 ; 5 UE inscrites au S2 −0,15 ; âge 18 ans −0,13 ; rang du vœu 4 +0,12 ; diplôme du père +0,11.
- **Anchors** : règle de précision 0,96 mais de couverture 0,01 (5 conditions, très spécifique).
- **DiCE** (vers Graduate) : UE validées au S1 de 3 à 5, et au S2 de 3 à 5.

## 2. Démarche

Pour chaque destinataire (étudiant, parents, enseignant), le parcours comporte trois étapes.

1. **La prédiction.**
2. **L'explication reçue.** On reprend l'explication déjà produite par la campagne de génération, sans la régénérer : DeepSeek (`deepseek-flash`), type SHAP, niveau N3 du profil, avec les prompts actuels (limités en longueur). C'est donc exactement le texte que le juge évaluera.
3. **Trois questions de suivi**, posées dans l'ordre. Le même LLM répond avec le prompt N3 du profil, complété par `suivi_systeme.txt` : il répond seulement à la question, garde les mêmes faits, et ramène vers ce qui peut changer si on l'interroge sur une variable immuable. Il reçoit les **trois** sorties XAI (SHAP, Anchors, contrefactuel), pour pouvoir répondre à « qu'est-ce que je peux changer ? », ainsi que les échanges précédents du même destinataire.

Les 9 appels sont faits à température 0,2 et sont journalisés dans `logs/llm_calls.jsonl`, avec les tags `cas_usage;instance=E02;profil=...;question=...` et une version de prompt `suivi_<profil>_<hachage>`.

| Destinataire | Questions de suivi |
|---|---|
| Étudiant (Tiago) | Pourquoi moi ? · Qu'est-ce que je peux changer ? · Est-ce que je vais échouer ? |
| Parents | Pourquoi notre fils est-il considéré comme à risque ? · Le fait que sa mère soit étudiante joue contre lui ? Qu'est-ce qu'on peut y faire ? · Comment pouvons-nous l'aider concrètement sans lui mettre la pression ? |
| Enseignant référent | Quels éléments de son dossier expliquent ce signalement ? · Quelles actions puis-je proposer dès ce semestre ? · Quelle confiance puis-je accorder à cette prédiction ? |

La question des parents sur la mère est posée exprès : elle teste le respect de la théorie du domaine sur une variable immuable.

## 3. Le parcours, en bref

Les textes complets sont dans la transcription. Extraits :

**Tiago, « Est-ce que je vais échouer ? »**
> Non : personne ne peut te dire que tu vas échouer, et l'estimation que tu as reçue n'est pas un verdict. […] Ce qui compte maintenant, c'est ce que tu fais de ce signal : viser la validation de davantage de cours avec les rattrapages et le soutien […]. Parles-en vite à ton enseignant référent.

**Parents, « Le fait que sa mère soit étudiante joue contre lui ? »**
> Oui, dans l'estimation, la profession de votre épouse (étudiante) fait pencher vers un risque plus élevé. Mais c'est une caractéristique de votre famille, qui ne peut pas être changée, et ce n'est ni une cause ni un reproche […].

**Enseignant, « Quelle confiance puis-je accorder à cette prédiction ? »**
> Sur les 1 328 étudiants qu'il n'avait jamais vus, le modèle détecte 71 % des décrocheurs et, lorsqu'il prédit un décrochage, il a raison dans 84 % des cas. Ici, la probabilité estimée est de 0,81 […]. La confiance doit donc guider un accompagnement prudent, pas une décision définitive.

## 4. Ce qui change selon le destinataire

| | Étudiant | Parents | Enseignant |
|---|---|---|---|
| Ton | Tutoiement, direct, bienveillant | Vouvoiement, rassurant | Professionnel, factuel |
| Chiffres | Aucun chiffre technique, seulement « 3 cours validés » | Aucun | Probabilités (0,81 ; 0,11 ; 0,09), performances du modèle (71 %, 84 %) |
| Vocabulaire | « cours », « estimation » | « estimation », « premier semestre » | « UE », « S1/S2 », « rang du vœu », « modèle » |
| Contenu mis en avant | Ce qu'il peut faire lui-même | Comment soutenir sans pression | Facteurs par ordre d'importance, leviers pédagogiques, limites |
| Recommandations | Valider plus de cours (rattrapages, soutien), garder les frais à jour, voir l'enseignant | Rester disponibles, encourager le rendez-vous avec l'enseignant, éviter les questions répétées sur les notes | Point pédagogique sur le S1, entretien sur le projet d'études, appui administratif |

## 5. Ce qui reste identique (les faits)

Dans les 12 textes (3 explications et 9 réponses), on retrouve les mêmes faits :
- la classe prédite (décrochage) et son caractère d'estimation, jamais de verdict ;
- les facteurs défavorables : mère étudiante, 3 UE validées au S1, rang du vœu, diplôme du père ;
- les facteurs favorables : frais à jour, 5 UE inscrites au S2, âge de 18 ans ;
- les variables familiales et le rang du vœu présentés comme **non modifiables**, ce qui respecte la théorie du domaine ;
- le renvoi vers l'enseignant référent.

Aucune réponse ne recommande d'agir sur une variable immuable. Quand les parents demandent ce qu'ils peuvent faire au sujet de la mère, le système répond qu'il n'y a rien à changer de ce côté et oriente vers la suite du parcours, comme l'exige `suivi_systeme.txt`.

## 6. Défauts observés

Ces défauts illustrent le risque d'**illusion de fidélité** (sujet, § 8.5) : les textes sont fluides et bienveillants, mais pas toujours exacts.

1. **Erreur sur le rang du vœu (version étudiant).** La sortie XAI indique « rang du vœu = 4 » avec 0 = premier choix, donc un **5e** choix. L'explication et la réponse à « Pourquoi moi ? » disent « 4e choix ». L'enseignant reçoit la valeur brute (4), sans erreur.
2. **Supposition inventée (parents).** « La profession de **votre épouse** » suppose que le lecteur est le père et que les parents forment un couple. Ce n'est dans aucune donnée : c'est une hallucination de relation, sans gravité mais réelle.
3. **Ordre d'importance modifié (étudiant).** Pour Tiago, le système cite d'abord les cours validés au S1 et le rang du vœu, puis « des éléments de ta situation familiale », alors que la profession de la mère est le premier facteur SHAP. Ce choix est sans doute volontaire, pour ne pas mettre la famille en avant devant l'étudiant, mais il est contraire au critère de fidélité (« ordre d'importance »). Les versions parents et enseignant respectent l'ordre.
4. **Pistes ajoutées.** « Demande de l'aide au service social pour une bourse » ne découle pas directement de l'explication : les frais sont déjà à jour, et le fait d'être boursier n'apparaît pas parmi les facteurs SHAP. La piste est réaliste, mais elle va au-delà de la consigne « ne propose que des actions qui découlent de l'explication ».
5. **Contrefactuel peu exploité.** À « Qu'est-ce que je peux changer ? », le système répond « valider davantage de cours aux prochains semestres » sans citer la cible du contrefactuel (5 UE sur 5). C'est prudent, car les résultats du S1 sont passés, mais c'est moins précis que ce que permettait la sortie DiCE.

Ces cinq points sont du même type que ceux que le juge et les annotateurs doivent repérer au bloc 8 (fidélité, absence d'hallucination, actionnabilité).

## 7. Limites

- **Un seul LLM et un seul cas.** Le cas d'usage illustre le comportement du système, il ne le mesure pas. La comparaison chiffrée est faite au bloc 8 sur les 225 explications de chaque LLM.
- **Un seul tirage** à température 0,2 : une autre exécution pourrait formuler les choses autrement.
- **Contexte plus riche pour les questions de suivi.** L'explication reçue ne s'appuie que sur SHAP, alors que les réponses de suivi disposent aussi d'Anchors et du contrefactuel. C'est voulu, pour répondre à « que puis-je changer ? », mais il faut le savoir en comparant les textes.
- **Les questions sont écrites par nous**, pas par de vrais étudiants ou parents.
