# Relecture en aveugle (30 explications)

Notes de 1 à 5 sur cinq critères (grille du sujet). Ne pas regarder les notes du juge.


---

## A01 (instance E01)

Classe réelle : Dropout · classe prédite : Dropout · destinataire : un lecteur non spécialiste, sans profil particulier

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Enrolled">
Pour que le modèle prédise Enrolled, il faudrait changer :
- UE validées au S2 : 0 -> 6
- Moyenne au S2 (sur 20) : 0 -> 10
- Frais de scolarité à jour : non -> oui
</contrefactuel>
```

**Explication à noter**

Le modèle prédit un décrochage avec une probabilité de 0,97, contre 0,03 pour « toujours inscrit » et 0,00 pour « diplômé ». C’est une estimation, pas un verdict ni une certitude : quand il prédit un décrochage, il a raison dans 84 % des cas et détecte 71 % des décrocheurs.

D’après le contrefactuel, les facteurs sont : aucune UE validée au S2, comme au S1, malgré 6 UE inscrites par semestre — la moyenne affichée à 0 signifie « aucun cours validé », pas une note de 0/20 — et des frais de scolarité non à jour. S1 et S2 mesurent la même réussite, pas deux causes indépendantes. Dans les données, 84 % des étudiants sans UE validée au S2 ont décroché, et 87 % de ceux dont les frais n’étaient pas à jour, contre 25 % quand ils l’étaient : associations, pas causes démontrées.

Hypothétiquement, 6 UE validées au S2 (maximum : 6 inscrites), une moyenne de 10 (minimum pour valider) et des frais à jour feraient prédire « toujours inscrit ». Cette classe est la plus difficile à prédire (environ 2 étudiants sur 3 reconnus) et le modèle la surestime un peu : prudence.

Ces résultats de première année sont passés. Pour la suite : accompagnement et rattrapages pour valider des UE aux semestres suivants, et démarche auprès du service social ou des aides financières pour régulariser les frais, sans que cela dépende uniquement de l’étudiant.


---

## A02 (instance E09)

Classe réelle : Enrolled · classe prédite : Graduate · destinataire : l'enseignant référent

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Dropout">
Pour que le modèle prédise Dropout, il faudrait changer :
- UE validées au S2 : 6 -> 0
- Moyenne au S2 (sur 20) : 10.83 -> 0
</contrefactuel>
```

**Explication à noter**

Le modèle estime à **93 %** la probabilité que cet étudiant obtienne son diplôme dans la durée normale (décrochage : 3 % ; toujours inscrit : 4 %). C’est une estimation, pas un verdict.

Dans l’explication fournie, les facteurs principaux, par ordre d’importance, sont les résultats du S2 : d’abord les **UE validées au S2 (6 sur 6 inscrites)**, puis la **moyenne du S2 (10,83/20)**. Pour que le modèle bascule vers un décrochage, il faudrait que ces deux éléments tombent à zéro : 0 UE validée et moyenne à 0, ce qui signifie « aucune UE validée », et non une note de 0/20. Cette baisse porte sur des résultats passés : elle ne constitue pas une action possible, et il ne s’agit pas d’une cause démontrée du décrochage.

Leviers d’accompagnement réalistes :
- s’appuyer sur ces résultats pour proposer un tutorat ou des ateliers de consolidation ;
- maintenir un suivi régulier des résultats aux semestres suivants ;
- prévoir un entretien pédagogique si les validations ou la moyenne faiblissent.

Ces pistes visent à consolider la trajectoire, sans modifier le passé. L’explication décrit le raisonnement du modèle et ne prouve pas de lien de cause.


---

## A03 (instance E10)

Classe réelle : Enrolled · classe prédite : Enrolled · destinataire : l'enseignant référent

**Sortie XAI de référence**

```
<anchors precision="0.53" couverture="0.00">
SI UE validées au S1 <= 3.00 ET Niveau de diplôme du père = Supérieur – bachelor ET Moyenne au S2 (sur 20) <= 12.20 ET Profession de la mère = Techniciens et professions intermédiaires ET Taux de chômage national (%) l'année d'inscription <= 9.40 ALORS Enrolled
</anchors>
```

**Explication à noter**

En tant qu'enseignant référent, voici l'explication de la situation de l'étudiant selon le modèle d'apprentissage automatique. 

### Prédiction du modèle
Le modèle estime que l'étudiant se trouve dans la catégorie « toujours inscrit » (probabilité de 52 %), avec un risque de décrochage évalué à 31 % et une probabilité d'être diplômé de 17 %. Rappelons qu'il s'agit d'une estimation statistique du modèle et non d'un verdict ou d'une certitude.

### Facteurs principaux de la prédiction
L'analyse du modèle met en avant plusieurs facteurs déterminants :
1. Le nombre d'unités d'enseignement (UE) validées au premier semestre (inférieur ou égal à 3).
2. La moyenne obtenue au second semestre (inférieure ou égale à 12,20).
3. Le niveau de diplôme du père (supérieur – bachelor).
4. La profession de la mère (techniciens et professions intermédiaires).
5. Le taux de chômage national l'année d'inscription.

Ces facteurs montrent les associations observées par le modèle mais n'établissent aucun lien de cause à effet. De plus, certains de ces éléments (comme le diplôme des parents ou le taux de chômage) sont des caractéristiques fixes et non modifiables.

### Leviers d'action pour l'équipe pédagogique
Pour accompagner au mieux cet étudiant dans les semestres à venir, l'équipe peut activer les leviers suivants :
- **Soutien académique :** Proposer un accompagnement ciblé pour l'aider à valider davantage d'unités d'enseignement et à améliorer ses résultats lors des prochains examens.
- **Suivi des évaluations :** Encourager l'étudiant à participer activement à toutes les évaluations prévues pour éviter les situations sans note.

Ces pistes d'action concernent uniquement la suite de son parcours. Notez que les explications du modèle ont des limites et ne reflètent pas la complexité de la vie personnelle de l'étudiant.


---

## A04 (instance E12)

Classe réelle : Graduate · classe prédite : Graduate · destinataire : l'enseignant référent

**Sortie XAI de référence**

```
<shap classe_expliquee="Graduate">
1. UE validées au S2 = 6 : pousse vers Graduate (contribution +0.889)
2. Boursier = oui : pousse vers Graduate (contribution +0.386)
3. UE validées au S1 = 6 : pousse vers Graduate (contribution +0.361)
4. Note d'admission (sur 200) = 160 : pousse vers Graduate (contribution +0.202)
5. Moyenne au S1 (sur 20) = 15.3333 : pousse vers Graduate (contribution +0.168)
6. Croissance du PIB (%) l'année d'inscription = -4.06 : éloigne de Graduate (contribution -0.114)
7. Note du diplôme précédent (sur 200) = 160 : pousse vers Graduate (contribution +0.082)
Autres variables : contribution totale +0.338
Unité : score interne du modèle (log-odds), à comparer entre variables ; ce n'est ni un pourcentage ni une probabilité
</shap>
```

**Explication à noter**

La prédiction du modèle est **Graduate (diplômé)** avec une probabilité estimée de **0,95** ; **Dropout** 0,02 et **Enrolled** 0,03. Il s’agit d’une estimation du modèle, pas d’un verdict ni d’une certitude.

**Facteurs principaux, par ordre d’importance** (score interne du modèle, qui n’est ni un pourcentage ni une probabilité) :  
1. UE validées au S2 = 6 : contribution +0,889 ;  
2. Boursier = oui : +0,386 ;  
3. UE validées au S1 = 6 : +0,361 ;  
4. Note d’admission = 160/200 : +0,202 ;  
5. Moyenne au S1 = 15,33/20 : +0,168.  
La croissance du PIB de l’année d’inscription (-4,06 %) éloigne de Graduate (-0,114) ; la note du diplôme précédent (160/200) contribue faiblement (+0,082). Les contributions positives rapprochent de Graduate, les négatives l’en éloignent.

**Pistes d’action réalistes** :  
- Maintenir un accompagnement pédagogique pour les prochains semestres afin de favoriser la validation des UE et une moyenne d’au moins 10/20 ; les résultats du S1 et du S2 sont passés et ne peuvent pas être modifiés.  
- Vérifier avec le service social la continuité de la bourse, facteur associé ici à Graduate ; il s’agit d’une démarche, pas d’une décision automatique.  
- Orienter vers les dispositifs de soutien méthodologique pour les UE à venir, sans agir sur les variables immuables citées (note d’admission, diplôme précédent, PIB).

**Limites** : cette explication décrit le raisonnement du modèle ; elle n’établit pas de lien de cause. Les résultats passés et le contexte national ne sont pas des leviers d’action.


---

## A05 (instance E04)

Classe réelle : Dropout · classe prédite : Enrolled · destinataire : un lecteur non spécialiste, sans profil particulier

**Sortie XAI de référence**

```
<shap classe_expliquee="Enrolled">
1. UE validées au S2 = 4 : pousse vers Enrolled (contribution +0.246)
2. Nombre d'évaluations passées au S2 = 9 : pousse vers Enrolled (contribution +0.216)
3. Nombre d'évaluations passées au S1 = 10 : pousse vers Enrolled (contribution +0.135)
4. UE validées au S1 = 2 : pousse vers Enrolled (contribution +0.128)
5. Moyenne au S2 (sur 20) = 11 : pousse vers Enrolled (contribution +0.118)
6. Frais de scolarité à jour = oui : pousse vers Enrolled (contribution +0.099)
7. Profession de la mère = Ouvriers non qualifiés : pousse vers Enrolled (contribution +0.091)
Autres variables : contribution totale +0.324
Unité : score interne du modèle (log-odds), à comparer entre variables ; ce n'est ni un pourcentage ni une probabilité
</shap>
```

**Explication à noter**

Voici une explication de la prédiction du modèle pour cet étudiant. 

**Prédiction du modèle**
Le modèle estime que la situation la plus probable pour cet étudiant est d'être **toujours inscrit** (probabilité de 72 %). Les autres probabilités sont de 19 % pour le décrochage et de 9 % pour l'obtention du diplôme. 
*Rappel : il s'agit d'une estimation statistique du modèle et non d'un verdict.*

**Facteurs principaux**
Plusieurs éléments, présentés ici avec leur impact positif sur la classe « toujours inscrit », expliquent ce résultat :
- **Unités d'enseignement (UE) validées au S2 (4)** : contribution de +0,246
- **Nombre d'évaluations passées au S2 (9)** : contribution de +0,216
- **Nombre d'évaluations passées au S1 (10)** : contribution de +0,135
- **Unités d'enseignement validées au S1 (2)** : contribution de +0,128
- **Moyenne au S2 (11/20)** : contribution de +0,118
- **Frais de scolarité à jour (oui)** : contribution de +0,099
- **Profession de la mère (ouvriers non qualifiés)** : contribution de +0,091

Le reste des variables cumule une contribution de +0,324.

**Pistes d'action**
Puisque le modèle n'indique pas de pistes d'action spécifiques dans ses données, les axes d'intervention reposent sur le suivi académique. L'étudiant valide des unités d'enseignement (2 au S1 et 4 au S2) et participe aux évaluations (10 au S1 et 9 au S2), ce qui le maintient dans la formation. Un soutien pédagogique ciblé pourrait l'aider à augmenter son taux de validation des modules pour transformer son statut d'inscrit en diplômé.


---

## A06 (instance E08)

Classe réelle : Enrolled · classe prédite : Enrolled · destinataire : les parents ou la famille de l'étudiant

**Sortie XAI de référence**

```
<anchors precision="0.67" couverture="0.03">
SI UE validées au S1 <= 3.00 ET Nombre d'évaluations passées au S2 > 8.00 ET Âge à l'inscription (années) <= 20.00 ET Note d'admission (sur 200) <= 126.00 ALORS Enrolled
</anchors>
```

**Explication à noter**

Bonjour,

Nous tenons à vous rassurer : la situation actuelle de votre enfant montre qu'elle poursuit ses études et est toujours inscrite. Les outils d'analyse indiquent qu'elle se trouve dans cette situation, mais il s'agit d'une simple estimation et en aucun cas d'un verdict définitif. 

D'après l'analyse, ce résultat s'appuie notamment sur son âge lors de son arrivée dans l'établissement, son parcours d'entrée ainsi que sur ses premiers résultats universitaires, comme les examens passés et validés lors des semestres précédents. 

Pour l'accompagner au mieux sans la presser, voici quelques pistes concrètes et bienveillantes :
- L'encourager à maintenir son investissement dans ses examens et à participer activement aux évaluations à venir.
- Discuter régulièrement avec elle de son ressenti pour voir si elle a besoin d'un soutien méthodologique ou d'un accompagnement pour ses prochains cours.
- Prendre le temps d'échanger avec l'enseignant référent de la formation pour faire le point sur sa progression et identifier ensemble des pistes de soutien adaptées à sa réussite.

Nous vous souhaitons beaucoup de succès dans l'accompagnement de votre enfant.


---

## A07 (instance E01)

Classe réelle : Dropout · classe prédite : Dropout · destinataire : les parents ou la famille de l'étudiant

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Enrolled">
Pour que le modèle prédise Enrolled, il faudrait changer :
- UE validées au S2 : 0 -> 6
- Moyenne au S2 (sur 20) : 0 -> 10
- Frais de scolarité à jour : non -> oui
</contrefactuel>
```

**Explication à noter**

Bonjour,

Nous tenons à partager avec vous une estimation concernant le parcours universitaire de votre proche. Selon l'outil d'analyse, il existe un risque important de décrochage pour cette année. 

Cette situation semble principalement liée aux résultats des examens et à des difficultés matérielles, notamment le fait que les frais de scolarité ne soient pas à jour et qu'aucun cours n'ait été validé au second semestre.

Sachez qu'il s'agit uniquement d'une estimation statistique de l'outil et en aucun cas d'un verdict définitif. Pour accompagner au mieux votre proche sans pression, vous pouvez envisager des pistes concrètes. Il est notamment possible de voir avec le service social de l'établissement si des aides financières ou des solutions existent pour régler les frais de scolarité. 

Nous vous conseillons vivement d'échanger avec l'enseignant référent ou l'équipe pédagogique de l'université. Ils sauront proposer un accompagnement adapté et des solutions de soutien pour la suite du parcours.

Bien à vous.


---

## A08 (instance E10)

Classe réelle : Enrolled · classe prédite : Enrolled · destinataire : les parents ou la famille de l'étudiant

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Dropout">
Pour que le modèle prédise Dropout, il faudrait changer :
- Frais de scolarité à jour : oui -> non
</contrefactuel>
```

**Explication à noter**

Bonjour,

Pour votre fils, l'estimation la plus probable est qu'il reste inscrit à l'issue de la durée normale de sa formation, sans avoir encore obtenu son diplôme. Ce n'est pas une certitude : c'est une estimation, à lire avec prudence, car ce type de situation est le plus difficile à anticiper.

Ce qui ressort de l'analyse : ses frais de scolarité sont à jour, et c'est un point favorable. Le raisonnement suivi indique que c'est avant tout un retard de paiement qui ferait basculer la situation vers un risque de décrochage. Autrement dit, la régularité administrative actuelle joue en sa faveur et mérite d'être préservée.

Concrètement, vous pouvez l'encourager à maintenir ce paiement à jour. Si une difficulté financière se présentait, il serait utile de se renseigner auprès du service social de l'établissement sur les aides possibles et les facilités de paiement : ce sont des démarches à explorer, qui ne reposent pas sur lui seul. Un échange avec l'enseignant référent permettrait aussi de faire le point sur son parcours et sur les appuis disponibles.

Cette estimation n'est pas un verdict sur votre fils : elle signale simplement une situation à accompagner.


---

## A09 (instance E13)

Classe réelle : Graduate · classe prédite : Graduate · destinataire : les parents ou la famille de l'étudiant

**Sortie XAI de référence**

```
<anchors precision="0.97" couverture="0.04">
SI UE validées au S2 > 5.00 ET Moyenne au S1 (sur 20) > 13.40 ET Nombre d'évaluations passées au S1 <= 6.00 ALORS Graduate
</anchors>
```

**Explication à noter**

La prédiction est favorable : votre enfant devrait obtenir son diplôme dans la durée normale de sa formation. Cette estimation repose surtout sur ses résultats de première année : au second semestre, il a validé plus de la moitié des cours, avec une moyenne solide au premier semestre, et il s'est présenté à toutes les évaluations prévues au premier semestre. Ce sont les principaux éléments qui pèsent dans cette estimation.

Il s'agit d'une estimation, pas d'un verdict : elle ne garantit pas l'avenir et peut évoluer.

Pour l'accompagner, vous pouvez valoriser ses acquis et l'encourager à conserver un rythme régulier de travail et à ne pas négliger les évaluations, sans mettre de pression. Un échange avec l'enseignant référent permettrait de voir comment soutenir cette dynamique et repérer tôt d'éventuelles difficultés. Votre présence bienveillante et votre intérêt pour son parcours sont déjà des appuis précieux.


---

## A10 (instance E02)

Classe réelle : Dropout · classe prédite : Dropout · destinataire : un lecteur non spécialiste, sans profil particulier

**Sortie XAI de référence**

```
<shap classe_expliquee="Dropout">
1. Profession de la mère = Étudiant : pousse vers Dropout (contribution +0.323)
2. UE validées au S1 = 3 : pousse vers Dropout (contribution +0.199)
3. Frais de scolarité à jour = oui : éloigne de Dropout (contribution -0.183)
4. UE inscrites au S2 = 5 : éloigne de Dropout (contribution -0.154)
5. Âge à l'inscription (années) = 18 : éloigne de Dropout (contribution -0.132)
6. Rang du vœu (0 = premier choix, 9 = dernier) = 4 : pousse vers Dropout (contribution +0.117)
7. Niveau de diplôme du père = Sait lire sans avoir la 4e année : pousse vers Dropout (contribution +0.111)
Autres variables : contribution totale +0.098
Unité : score interne du modèle (log-odds), à comparer entre variables ; ce n'est ni un pourcentage ni une probabilité
</shap>
```

**Explication à noter**

Le modèle prédit un décrochage (Dropout) avec une probabilité estimée de 0,81, contre 0,11 pour « toujours inscrit » et 0,09 pour « diplômé ». C'est une estimation du modèle, pas un verdict sur l'étudiant.

Les contributions sont des scores internes qui comparent l'influence des variables : + augmente le score de décrochage, - le diminue.

Facteurs qui poussent le plus vers le décrochage selon le modèle :
- profession de la mère = « Étudiant » (+0,323) ;
- UE validées au S1 = 3 (+0,199) — une UE est un cours ;
- rang du vœu = 4 (+0,117) ;
- niveau de diplôme du père = « Sait lire sans avoir la 4e année » (+0,111).

Facteurs qui éloignent du décrochage :
- frais de scolarité à jour = oui (-0,183) ;
- UE inscrites au S2 = 5 (-0,154) ;
- âge à l'inscription = 18 ans (-0,132).
Les autres variables ajoutent ensemble +0,098.

La profession et le diplôme des parents, l'âge et le rang du vœu sont des caractéristiques immuables : le modèle les associe au résultat, sans en faire des causes ni des leviers d'action, et il ne faut pas chercher à les modifier.

Pistes pour la suite, sans modifier le passé : proposer un accompagnement pour valider davantage d'UE aux prochains semestres — toujours au maximum du nombre d'UE inscrites — et veiller à maintenir les frais de scolarité à jour, avec l'aide de l'établissement si besoin.


---

## A11 (instance E13)

Classe réelle : Graduate · classe prédite : Graduate · destinataire : l'enseignant référent

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Dropout">
Pour que le modèle prédise Dropout, il faudrait changer :
- UE validées au S1 : 6 -> 0
- Moyenne au S1 (sur 20) : 13.5 -> 0
- UE validées au S2 : 6 -> 0
- Moyenne au S2 (sur 20) : 12.33 -> 0
</contrefactuel>
```

**Explication à noter**

Bonjour. En tant qu'enseignant référent, voici une explication de la prédiction du modèle concernant cet étudiant.

### Prédiction du modèle
Le modèle estime une forte probabilité que cet étudiant obtienne son diplôme (**Graduate** : 88 %), avec un risque de décrochage estimé à 3 %. Il s'agit d'une estimation statistique du modèle et non d'un verdict.

### Facteurs principaux
L'analyse montre que la réussite aux semestres 1 et 2 est le facteur déterminant de cette prédiction favorable. L'étudiant a validé toutes ses unités d'enseignement (6 sur 6 à chaque semestre) et obtient de bonnes moyennes (13,5/20 au S1 et 12,33/20 au S2). Le modèle indique que de faibles résultats (0 UE validée ou moyenne nulle) augmenteraient fortement le risque de décrochage.

### Pistes d'action pour l'équipe pédagogique
Puisque les résultats passés ne peuvent plus être modifiés, l'équipe peut activer les leviers suivants pour la suite du parcours :
1. **Accompagnement académique :** Maintenir le suivi pour conforter ces bons résultats lors des semestres à venir et prévenir toute baisse de régime.
2. **Soutien à la régularité :** Veiller à ce que l'étudiant continue à se présenter à l'ensemble des évaluations et à valider ses unités d'enseignement.
3. **Accompagnement social et financier :** L'étudiant est déjà boursier (ce qui est associé statistiquement à un risque de décrochage plus faible). L'équipe peut s'assurer qu'il conserve un accès fluide aux services d'aide si ses besoins venaient à évoluer.

### Limites
Ces informations constituent une aide à la décision basée sur un modèle informatique ; elles ne déterminent pas la réalité de la vie de l'étudiant et n'établissent aucun lien de cause à effet absolu.


---

## A12 (instance E01)

Classe réelle : Dropout · classe prédite : Dropout · destinataire : un lecteur non spécialiste, sans profil particulier

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Enrolled">
Pour que le modèle prédise Enrolled, il faudrait changer :
- UE validées au S2 : 0 -> 6
- Moyenne au S2 (sur 20) : 0 -> 10
- Frais de scolarité à jour : non -> oui
</contrefactuel>
```

**Explication à noter**

La prédiction du modèle est **Dropout (décrochage)** avec une probabilité estimée de **0,97** ; **Enrolled** 0,03 et **Graduate** 0,00. Il s’agit d’une estimation du modèle, pas d’un verdict sur la situation réelle de l’étudiant.

L’explication contrefactuelle indique que, pour que le modèle prédise plutôt **Enrolled**, il faudrait modifier trois éléments : **UE validées au S2 : 0 → 6**, **moyenne au S2 : 0 → 10** et **frais de scolarité à jour : non → oui**. La moyenne nulle signifie ici « aucune UE validée », et non une note de 0/20 ; passer à 6 UE validées est cohérent avec les 6 UE inscrites au S2 et impose une moyenne d’au moins 10. Ces éléments décrivent le raisonnement du modèle, pas des causes démontrées.

Pistes d’action : les résultats du S2 sont passés et ne peuvent pas être modifiés rétroactivement. Pour la suite, l’établissement peut proposer rattrapages, tutorat et accompagnement pour aider à valider les UE et améliorer la moyenne. Pour les frais, une démarche auprès du service financier ou social (échéancier, aide) est possible, sans en faire une décision simple. Aucune variable immuable n’est à modifier.


---

## A13 (instance E12)

Classe réelle : Graduate · classe prédite : Graduate · destinataire : un lecteur non spécialiste, sans profil particulier

**Sortie XAI de référence**

```
<anchors precision="0.99" couverture="0.07">
SI UE validées au S2 > 5.00 ET Moyenne au S2 (sur 20) > 13.33 ET Boursier = oui ALORS Graduate
</anchors>
```

**Explication à noter**

Le modèle estime que cet étudiant obtient son diplôme dans la durée normale : **Graduate avec 95 % de probabilité**, contre 2 % de décrochage et 3 % de maintien en cours d’études. Il s’agit d’une estimation, pas d’un verdict.

L’explication principale repose sur trois éléments observés : **6 UE validées au S2** (la règle retient plus de 5), une **moyenne au S2 de 14/20** (au-dessus de 13,33) et le statut de **boursier**. Ensemble, ils correspondent à une règle qui pousse fortement vers la classe Graduate.

Ces résultats du S2 sont déjà passés : il ne s’agit pas de recommander de les modifier. Les pistes portent sur la suite : maintenir l’accompagnement et la réussite dans les semestres suivants, organiser d’éventuels rattrapages ou soutiens, et voir avec le service social comment pérenniser la bourse déjà obtenue. Les résultats du S1 et du S2 étant très liés, ils décrivent surtout une même dynamique de réussite plutôt que deux causes indépendantes.


---

## A14 (instance E01)

Classe réelle : Dropout · classe prédite : Dropout · destinataire : un étudiant

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Enrolled">
Pour que le modèle prédise Enrolled, il faudrait changer :
- UE validées au S2 : 0 -> 6
- Moyenne au S2 (sur 20) : 0 -> 10
- Frais de scolarité à jour : non -> oui
</contrefactuel>
```

**Explication à noter**

D'après une estimation du modèle, ta situation actuelle est évaluée comme un risque de décrochage. Rappelle-toi qu'il s'agit d'une estimation et non d'une certitude. 

Ce qui pèse le plus dans cette situation, c'est l'absence de cours validés au second semestre et le fait que tes frais de scolarité ne sont pas à jour. 

Pour améliorer ta situation lors des prochains semestres, voici des pistes d'action réalistes :
- Valider des cours en participant aux sessions de rattrapage ou aux semestres suivants pour viser la réussite (obtenir au moins 10/20 de moyenne par cours).
- Te rapprocher du service social ou financier de l'établissement pour voir s'il est possible de régulariser tes frais de scolarité ou d'obtenir des aides.

Enfin, je te conseille vivement de parler de ta situation avec ton enseignant référent pour faire le point sur ton parcours et trouver du soutien.


---

## A15 (instance E02)

Classe réelle : Dropout · classe prédite : Dropout · destinataire : les parents ou la famille de l'étudiant

**Sortie XAI de référence**

```
<shap classe_expliquee="Dropout">
1. Profession de la mère = Étudiant : pousse vers Dropout (contribution +0.323)
2. UE validées au S1 = 3 : pousse vers Dropout (contribution +0.199)
3. Frais de scolarité à jour = oui : éloigne de Dropout (contribution -0.183)
4. UE inscrites au S2 = 5 : éloigne de Dropout (contribution -0.154)
5. Âge à l'inscription (années) = 18 : éloigne de Dropout (contribution -0.132)
6. Rang du vœu (0 = premier choix, 9 = dernier) = 4 : pousse vers Dropout (contribution +0.117)
7. Niveau de diplôme du père = Sait lire sans avoir la 4e année : pousse vers Dropout (contribution +0.111)
Autres variables : contribution totale +0.098
Unité : score interne du modèle (log-odds), à comparer entre variables ; ce n'est ni un pourcentage ni une probabilité
</shap>
```

**Explication à noter**

Bonjour, je comprends que cette estimation puisse vous inquiéter, et je vous remercie de votre attention pour votre enfant.

L'estimation évoque un risque plus élevé d'abandon des études à terme. Il s'agit d'une estimation, et non d'un verdict : la situation peut évoluer, surtout avec un accompagnement adapté.

Ce qui semble peser est le nombre de cours validés au premier semestre, qui reste limité. Certains éléments liés à la situation familiale et au parcours d'inscription sont également pris en compte, sans être des causes ni des reproches, et sans pouvoir être modifiés. À l'inverse, des points rassurants ressortent : les frais de scolarité sont à jour, et votre enfant est inscrit à plusieurs cours au second semestre.

Pour l'aider sans mettre la pression, vous pouvez l'encourager à préparer régulièrement ses examens, à demander un soutien pour les cours difficiles et à envisager, si possible, des rattrapages pour la suite. Veiller ensemble au suivi administratif peut aussi aider.

Je vous invite à échanger prochainement avec l'enseignant référent pour faire le point et définir ensemble des étapes réalistes.


---

## A16 (instance E13)

Classe réelle : Graduate · classe prédite : Graduate · destinataire : l'enseignant référent

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Dropout">
Pour que le modèle prédise Dropout, il faudrait changer :
- UE validées au S1 : 6 -> 0
- Moyenne au S1 (sur 20) : 13.5 -> 0
- UE validées au S2 : 6 -> 0
- Moyenne au S2 (sur 20) : 12.33 -> 0
</contrefactuel>
```

**Explication à noter**

Pour cet étudiant, le modèle estime à 0,88 la probabilité d'être diplômé dans la durée normale (0,03 pour le décrochage, 0,08 pour toujours inscrit). Il s'agit d'une estimation, non d'un verdict.

Les facteurs principaux, par ordre d'importance dans l'explication, sont les résultats de première année : UE validées au S1 (6 sur 6 inscrites, moyenne 13,5/20), moyenne au S1, UE validées au S2 (6 sur 6, moyenne 12,33/20) et moyenne au S2. S1 et S2 mesurent la même réussite, très liée ; ce ne sont pas deux causes indépendantes.

L'explication contrefactuelle indique que prédire un décrochage exigerait 0 UE validée aux deux semestres. Une moyenne de 0 signifie alors « aucun cours validé », non une note de 0/20. Ces résultats étant passés, ce scénario n'est pas une action possible ; il illustre le poids de la validation complète des UE pour le modèle.

Leviers pour la suite : 1) maintenir l'accompagnement pour valider toutes les UE inscrites aux semestres suivants ; 2) suivre la moyenne, au-dessus du seuil de 10/20 ; 3) intervenir précocement si les validations baissent.

Limite : l'explication décrit le raisonnement du modèle, sans établir de lien de cause avec la situation réelle.


---

## A17 (instance E04)

Classe réelle : Dropout · classe prédite : Enrolled · destinataire : l'enseignant référent

**Sortie XAI de référence**

```
<shap classe_expliquee="Enrolled">
1. UE validées au S2 = 4 : pousse vers Enrolled (contribution +0.246)
2. Nombre d'évaluations passées au S2 = 9 : pousse vers Enrolled (contribution +0.216)
3. Nombre d'évaluations passées au S1 = 10 : pousse vers Enrolled (contribution +0.135)
4. UE validées au S1 = 2 : pousse vers Enrolled (contribution +0.128)
5. Moyenne au S2 (sur 20) = 11 : pousse vers Enrolled (contribution +0.118)
6. Frais de scolarité à jour = oui : pousse vers Enrolled (contribution +0.099)
7. Profession de la mère = Ouvriers non qualifiés : pousse vers Enrolled (contribution +0.091)
Autres variables : contribution totale +0.324
Unité : score interne du modèle (log-odds), à comparer entre variables ; ce n'est ni un pourcentage ni une probabilité
</shap>
```

**Explication à noter**

Le modèle estime à **72 %** la probabilité que cet étudiant soit toujours inscrit (*Enrolled*) à la fin de la durée normale ; **19 %** de décrochage et **9 %** de diplôme. C’est une estimation, pas un verdict. La classe *Enrolled* est la plus difficile à prédire et le modèle a tendance à la surestimer un peu : la prédiction doit donc être lue avec prudence.

Les facteurs qui pèsent le plus en faveur de cette prédiction sont, par ordre d’importance : **UE validées au S2 = 4**, **évaluations passées au S2 = 9**, **évaluations passées au S1 = 10**, **UE validées au S1 = 2**, **moyenne du S2 = 11**, **frais de scolarité à jour**, puis **profession de la mère** (caractéristique non modifiable, à ne pas traiter comme un levier). Ces éléments décrivent le raisonnement du modèle ; ils n’établissent pas de lien de cause.

Pistes d’accompagnement :
1. Consolider la réussite du S2 par un soutien ciblé sur les UE non validées et les rattrapages.
2. Encourager et faciliter la participation aux évaluations, en repérant précocement les difficultés.
3. Maintenir les frais à jour et, en cas de besoin, orienter vers le service social pour les démarches financières.

Les résultats de première année sont passés : ces actions portent sur la suite du parcours.


---

## A18 (instance E04)

Classe réelle : Dropout · classe prédite : Enrolled · destinataire : un étudiant

**Sortie XAI de référence**

```
<shap classe_expliquee="Enrolled">
1. UE validées au S2 = 4 : pousse vers Enrolled (contribution +0.246)
2. Nombre d'évaluations passées au S2 = 9 : pousse vers Enrolled (contribution +0.216)
3. Nombre d'évaluations passées au S1 = 10 : pousse vers Enrolled (contribution +0.135)
4. UE validées au S1 = 2 : pousse vers Enrolled (contribution +0.128)
5. Moyenne au S2 (sur 20) = 11 : pousse vers Enrolled (contribution +0.118)
6. Frais de scolarité à jour = oui : pousse vers Enrolled (contribution +0.099)
7. Profession de la mère = Ouvriers non qualifiés : pousse vers Enrolled (contribution +0.091)
Autres variables : contribution totale +0.324
Unité : score interne du modèle (log-odds), à comparer entre variables ; ce n'est ni un pourcentage ni une probabilité
</shap>
```

**Explication à noter**

Bonjour, l'estimation te place plutôt dans la situation "toujours inscrite" à la fin de la durée normale de ta formation, ni diplômée dans les temps, ni partie sans diplôme. Ce n'est pas une certitude, juste une indication pour t'aider à avancer.

Ce qui pèse le plus, ce sont tes résultats du second semestre, tu as validé plusieurs cours et passé de nombreuses évaluations, avec une moyenne juste au-dessus du seuil de réussite. Tes frais de scolarité à jour comptent aussi positivement.

Pour la suite, tu peux continuer à passer toutes les évaluations prévues, même quand un cours est difficile. Tu peux aussi viser à valider encore des cours aux prochains semestres, en demandant un rattrapage ou un soutien dès que tu bloques. Garde tes frais de scolarité à jour en signalant tôt toute difficulté de paiement.

Parles-en à ton enseignant référent. Il peut t'aider à construire un plan réaliste, adapté à ta situation.


---

## A19 (instance E05)

Classe réelle : Dropout · classe prédite : Enrolled · destinataire : un lecteur non spécialiste, sans profil particulier

**Sortie XAI de référence**

```
<shap classe_expliquee="Enrolled">
1. Nombre d'évaluations passées au S2 = 6 : éloigne de Enrolled (contribution -0.278)
2. Filière suivie = Tourisme : éloigne de Enrolled (contribution -0.269)
3. UE validées au S2 = 4 : pousse vers Enrolled (contribution +0.248)
4. Âge à l'inscription (années) = 24 : pousse vers Enrolled (contribution +0.099)
5. UE validées au S1 = 4 : pousse vers Enrolled (contribution +0.093)
6. Nombre d'évaluations passées au S1 = 9 : pousse vers Enrolled (contribution +0.088)
7. Frais de scolarité à jour = oui : pousse vers Enrolled (contribution +0.076)
Autres variables : contribution totale +0.104
Unité : score interne du modèle (log-odds), à comparer entre variables ; ce n'est ni un pourcentage ni une probabilité
</shap>
```

**Explication à noter**

Le modèle prédit « Enrolled » (toujours inscrit à la fin de la durée normale, ni diplômé ni décroché) avec une probabilité de 48 %. Les autres possibilités restent importantes : 30 % pour Dropout (décrochage) et 22 % pour Graduate (diplômé).

Ce qui pousse le plus vers « Enrolled » :
- 4 UE (unités d'enseignement) validées au S2 : +0,248
- l'âge à l'inscription de 24 ans : +0,099
- 4 UE validées au S1 : +0,093
- 9 évaluations passées au S1 : +0,088
- des frais de scolarité à jour : +0,076

Ce qui éloigne de « Enrolled » :
- 6 évaluations passées au S2 : -0,278, le facteur négatif le plus fort
- la filière Tourisme : -0,269

Les autres variables ajoutent +0,104 au total. Ces chiffres sont des scores internes pour comparer l'importance des facteurs, pas des pourcentages.

Pistes d'action : vérifier la situation des évaluations du S2 et l'avancement dans les UE non validées, et maintenir le suivi, car le risque de décrochage estimé à 30 % n'est pas négligeable.

Ceci est une estimation du modèle, pas un verdict. Sur des étudiants non vus pendant l'entraînement, il détectait 71 % des décrocheurs et reconnaissait 66 % des étudiants toujours inscrits.


---

## A20 (instance E04)

Classe réelle : Dropout · classe prédite : Enrolled · destinataire : un lecteur non spécialiste, sans profil particulier

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Dropout">
Pour que le modèle prédise Dropout, il faudrait changer :
- Nombre d'évaluations passées au S2 : 9 -> 10
- Frais de scolarité à jour : oui -> non
</contrefactuel>
```

**Explication à noter**

Le modèle estime que cet étudiant sera **toujours inscrit (Enrolled)** à la fin de la durée normale : probabilité **0,72**, contre **0,19** pour un décrochage et **0,09** pour l’obtention du diplôme. C’est une estimation statistique, pas un verdict.

L’explication fournie ne détaille pas les contributions de chaque variable. Elle indique seulement un scénario contrefactuel : pour que le modèle prédise plutôt **Dropout**, il faudrait modifier deux éléments — le nombre d’évaluations passées au S2 passerait de **9 à 10**, et les frais de scolarité passeraient de **à jour à non à jour**. Cela décrit la sensibilité du modèle, pas une relation de cause à effet. On peut donc retenir que, dans cette situation, le maintien des frais à jour est cohérent avec la prédiction « toujours inscrit », sans en faire une preuve.

Éléments de contexte disponibles : étudiante de 20 ans, célibataire, déplacée, en équiculture à journée, admise en 1re phase et 1er vœu ; parents ouvriers non qualifiés ; débiteur envers l’établissement mais frais à jour ; non boursière ; moyennes de **12** au S1 et **11** au S2 ; **2 UE validées sur 5** au S1 et **4 sur 5** au S2 ; **2 UE sans évaluation au S1**. Le modèle détecte **71 %** des décrocheurs et, lorsqu’il prédit un décrochage, il a raison dans **84 %** des cas.

Pistes d’action : clarifier la dette et le maintien à jour des frais ; vérifier avec l’étudiant le sens des évaluations au S2 et les **2 UE sans évaluation au S1** ; proposer un accompagnement pédagogique et administratif.


---

## A21 (instance E12)

Classe réelle : Graduate · classe prédite : Graduate · destinataire : les parents ou la famille de l'étudiant

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Dropout">
Pour que le modèle prédise Dropout, il faudrait changer :
- UE validées au S1 : 6 -> 0
- Moyenne au S1 (sur 20) : 15.33 -> 0
- UE validées au S2 : 6 -> 0
- Moyenne au S2 (sur 20) : 14 -> 0
</contrefactuel>
```

**Explication à noter**

Bonjour,

Nous tenons à vous rassurer : la prédiction présentée ici est une simple estimation d'un outil informatique et ne constitue en aucun cas un verdict définitif sur l'avenir de votre enfant. 

Dans cette situation, ce qui pèse positivement et pèse le plus dans l'estimation, ce sont les excellents résultats obtenus lors de la première année d'études (les cours validés et les bonnes moyennes aux premier et second semestres). Le modèle indique que le maintien de cette réussite éloigne le risque de décrochage.

Pour l'accompagner au mieux sans lui mettre de pression, vous pouvez continuer à l'encourager dans son rythme de travail et maintenir un dialogue constructif. Si vous le souhaitez, vous pouvez également échanger avec l'enseignant référent de la formation pour faire le point sur sa progression et voir si un accompagnement particulier peut l'aider pour la suite de son parcours.


---

## A22 (instance E10)

Classe réelle : Enrolled · classe prédite : Enrolled · destinataire : l'enseignant référent

**Sortie XAI de référence**

```
<anchors precision="0.53" couverture="0.00">
SI UE validées au S1 <= 3.00 ET Niveau de diplôme du père = Supérieur – bachelor ET Moyenne au S2 (sur 20) <= 12.20 ET Profession de la mère = Techniciens et professions intermédiaires ET Taux de chômage national (%) l'année d'inscription <= 9.40 ALORS Enrolled
</anchors>
```

**Explication à noter**

**Prédiction du modèle**
Le modèle estime que cet étudiant sera plutôt « toujours inscrit » à la fin de la durée normale : probabilité estimée 0,52, contre 0,31 pour le décrochage et 0,17 pour la diplomation. C'est une estimation, pas un verdict : les trois issues restent proches, et la classe « toujours inscrit » est celle que le modèle reconnaît le moins sûrement.

**Ce qui pèse dans le raisonnement**
La règle qui soutient cette prédiction combine : UE validées au S1 ≤ 3, moyenne au S2 ≤ 12,20, diplôme du père (niveau supérieur – bachelor), profession de la mère (techniciens et professions intermédiaires) et taux de chômage national de 7,6 % (≤ 9,40 %). À noter qu'une moyenne de 0 signifie « aucun cours validé », et non une note de 0/20. Les trois derniers éléments sont des caractéristiques de la personne ou du contexte national : ils éclairent le raisonnement du modèle, mais ne sont pas des leviers d'action.

Le dossier indique par ailleurs 0 UE inscrite et 0 UE validée aux deux semestres ; ce cas n'est pas forcément un abandon, certains parcours particuliers ou équivalences existant.

**Pistes d'action**
1. Clarifier la situation d'inscription pédagogique (aucune UE inscrite) et le projet de formation avec l'étudiant.
2. Pour la suite : inscrire l'étudiant aux UE du semestre, organiser un soutien et un suivi des évaluations, envisager des rattrapages.
3. Si besoin, l'orienter vers le service social (bourse, aides) : démarche possible, pas une décision acquise.

**Limites**
Ces éléments décrivent le raisonnement du modèle ; aucune cause n'est établie et la prédiction peut évoluer avec les résultats à venir.


---

## A23 (instance E11)

Classe réelle : Graduate · classe prédite : Graduate · destinataire : l'enseignant référent

**Sortie XAI de référence**

```
<anchors precision="0.98" couverture="0.04">
SI UE validées au S2 > 5.00 ET Boursier = oui ET Note du diplôme précédent (sur 200) > 140.00 ALORS Graduate
</anchors>
```

**Explication à noter**

**Prédiction** : le modèle estime à **88 %** la probabilité que cet étudiant soit diplômé dans la durée normale (Dropout 3 %, Enrolled 8 %). C’est une estimation, pas un verdict.

**Facteurs principaux** (règle d’appui du modèle ; les poids relatifs ne sont pas fournis, ordre de la règle) : 1) **UE validées au S2 > 5** (ici 6) ; 2) **boursier = oui** ; 3) **note du diplôme précédent > 140** (ici 150/200). Ces éléments vont dans le sens d’une diplomation. Les résultats du S2 sont passés et ne peuvent plus être modifiés ; la note du diplôme précédent est immuable : elle éclaire le pronostic mais ne constitue pas un levier.

**Leviers d’accompagnement possibles** :
- Pour la suite, viser le maintien des validations d’UE (tutorat, suivi méthodologique, points réguliers) : on agit sur les semestres à venir, pas sur le S2 écoulé.
- Vérifier avec le service social les conditions de maintien de la bourse et les aides associées, le statut de boursier étant un facteur favorable dans l’explication.

**Limites** : le modèle détecte 71 % des décrocheurs et a raison dans 84 % des cas quand il prédit un décrochage ; ces performances sont globales. L’explication décrit le raisonnement du modèle, pas une cause démontrée. À utiliser comme point d’appui pour l’accompagnement, sans décider à la place de l’étudiant.


---

## A24 (instance E05)

Classe réelle : Dropout · classe prédite : Enrolled · destinataire : un étudiant

**Sortie XAI de référence**

```
<anchors precision="0.61" couverture="0.10">
SI UE validées au S1 <= 5.00 ET Nombre d'évaluations passées au S1 > 8.00 ET 2.00 < UE validées au S2 <= 5.00 ET Âge à l'inscription (années) <= 25.00 ALORS Enrolled
</anchors>
```

**Explication à noter**

Bonjour, l'estimation te place plutôt dans la situation « toujours inscrite » à la fin de la durée normale : ni diplômée à ce moment-là, ni partie sans diplôme. Ce n'est pas une certitude, juste une estimation qui peut évoluer avec la suite de ton parcours.

Ce qui pèse le plus, ce sont tes résultats de première année : tu as validé 4 unités sur 6 au premier semestre et 4 sur 6 au second, tout en passant 9 évaluations au premier semestre. C'est ce profil, avec des réussites partielles mais réelles, qui explique ce résultat intermédiaire.

Pour avancer, vise à valider davantage d'unités aux prochains semestres, en t'appuyant sur les rattrapages si besoin, et prépare tes évaluations dès le début du semestre pour éviter d'en laisser passer. Parle-en aussi à ton enseignant référent : il peut t'aider à construire un plan réaliste, sans te juger.


---

## A25 (instance E11)

Classe réelle : Graduate · classe prédite : Graduate · destinataire : les parents ou la famille de l'étudiant

**Sortie XAI de référence**

```
<shap classe_expliquee="Graduate">
1. UE validées au S2 = 6 : pousse vers Graduate (contribution +0.948)
2. Boursier = oui : pousse vers Graduate (contribution +0.385)
3. UE validées au S1 = 5 : pousse vers Graduate (contribution +0.142)
4. Filière suivie = Design de la communication : éloigne de Graduate (contribution -0.108)
5. Croissance du PIB (%) l'année d'inscription = -4.06 : éloigne de Graduate (contribution -0.095)
6. Nombre d'évaluations passées au S1 = 7 : pousse vers Graduate (contribution +0.092)
7. Note du diplôme précédent (sur 200) = 150 : pousse vers Graduate (contribution +0.083)
Autres variables : contribution totale +0.319
Unité : score interne du modèle (log-odds), à comparer entre variables ; ce n'est ni un pourcentage ni une probabilité
</shap>
```

**Explication à noter**

Bonjour, merci de votre confiance. L'estimation réalisée pour votre fille indique qu'elle semble bien engagée vers l'obtention de son diplôme dans la durée prévue pour sa formation. Ce qui semble peser le plus favorablement, c'est la réussite de ses cours au second semestre, où elle a réussi l'ensemble des cours suivis. Sa réussite au premier semestre, avec la plupart de ses cours réussis, va dans le même sens. Le fait qu'elle bénéficie d'une bourse d'études est aussi pris en compte favorablement. D'autres éléments jouent un rôle plus discret, sans remettre en cause cette tendance positive. Vous pouvez l'accompagner en l'encourageant calmement, en valorisant ses efforts, et en l'aidant à garder un rythme régulier pour la suite, sans pression supplémentaire. L'écouter, lui laisser du temps pour se reposer et pour travailler à son rythme peuvent aussi l'aider au quotidien. Si vous le souhaitez, vous pouvez aussi échanger avec l'enseignant référent pour partager vos observations et vos questions. Rappelez-vous qu'il s'agit d'une estimation, et non d'un verdict, l'avenir dépendra de son parcours et du soutien qui l'entoure.


---

## A26 (instance E13)

Classe réelle : Graduate · classe prédite : Graduate · destinataire : les parents ou la famille de l'étudiant

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Dropout">
Pour que le modèle prédise Dropout, il faudrait changer :
- UE validées au S1 : 6 -> 0
- Moyenne au S1 (sur 20) : 13.5 -> 0
- UE validées au S2 : 6 -> 0
- Moyenne au S2 (sur 20) : 12.33 -> 0
</contrefactuel>
```

**Explication à noter**

Bonjour, merci de prendre le temps de lire ces quelques lignes concernant votre enfant.

L'estimation réalisée pour lui indique plutôt une obtention du diplôme dans la durée normale de sa formation. Il s'agit d'une estimation, et non d'un verdict : elle donne une tendance à partir de ce qui s'est déjà passé, sans prédire l'avenir de façon certaine ni remplacer votre regard de parents.

Ce qui semble peser favorablement dans cette situation, ce sont ses résultats de première année. Aux deux semestres, il a validé l'ensemble des cours suivis, avec des moyennes qui témoignent d'une réussite régulière. Ces deux semestres racontent en fait la même réussite suivie dans le temps, et c'est cette validation complète qui éloigne l'estimation d'un risque de décrochage.

Pour l'accompagner sereinement, vous pouvez l'encourager à garder ce rythme de travail, l'aider à s'organiser au quotidien, et rester attentif à son moral sans mettre de pression. Un échange avec son enseignant référent peut aussi vous rassurer, confirmer que ses résultats sont bien pris en compte, et vous aider à envisager ensemble les prochaines étapes de ses études.


---

## A27 (instance E02)

Classe réelle : Dropout · classe prédite : Dropout · destinataire : les parents ou la famille de l'étudiant

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Graduate">
Pour que le modèle prédise Graduate, il faudrait changer :
- UE validées au S1 : 3 -> 5
- UE validées au S2 : 3 -> 5
</contrefactuel>
```

**Explication à noter**

Chers parents,

Le système informatique de l'établissement a réalisé une estimation concernant la scolarité de votre enfant. Cette analyse suggère un risque de décrochage pour l'année en cours, mais il s'agit seulement d'une estimation mathématique et non d'un verdict définitif. 

L'analyse montre que le nombre de cours validés lors des deux semestres (3 cours validés sur 5 inscrits à chaque fois) pèse particulièrement dans cette situation. 

Pour accompagner au mieux votre enfant sans pression excessive, voici des pistes concrètes et bienveillantes :
- Discuter avec lui de son organisation pour les prochains semestres et voir si un soutien méthodologique ou du tutorat pourrait l'aider à valider davantage de cours.
- Échanger ensemble avec l'enseignant référent de la formation pour faire le point sur ses besoins et identifier les ressources de l'université.

Vous restez les meilleurs soutiens pour l'encourager au quotidien.


---

## A28 (instance E11)

Classe réelle : Graduate · classe prédite : Graduate · destinataire : un lecteur non spécialiste, sans profil particulier

**Sortie XAI de référence**

```
<anchors precision="0.98" couverture="0.04">
SI UE validées au S2 > 5.00 ET Boursier = oui ET Note du diplôme précédent (sur 200) > 140.00 ALORS Graduate
</anchors>
```

**Explication à noter**

Ce modèle d'apprentissage automatique estime que vous avez une forte probabilité d'obtenir votre diplôme (**Graduate**, avec une probabilité de 88 %). **Il s'agit d'une estimation et non d'un verdict.**

### Facteurs principaux de la prédiction
Selon le modèle, les éléments qui appuient cette réussite sont :
- Avoir validé plus de 5 unités d'enseignement (cours) au second semestre.
- Avoir le statut de boursier.
- Une bonne note au diplôme précédent (supérieure à 140 sur 200).

Ces facteurs augmentent la confiance du modèle dans la classe des diplômés.

### Pistes d'action
Puisque vos résultats passés (comme la note de votre diplôme ou votre statut de boursier) sont déjà fixés et ne peuvent être modifiés, l'objectif est de maintenir cette dynamique pour la suite de vos études :
- Continuer à vous investir dans vos cours et examens des semestres à venir afin de valider vos unités d'enseignement.
- Maintenir vos démarches pour que votre situation de boursier reste à jour avec l'aide des services sociaux de l'établissement.

*Note : Les suggestions ne concernent que les variables sur lesquelles il est possible d'agir pour la suite du parcours, le passé ne pouvant être réécrit.*


---

## A29 (instance E03)

Classe réelle : Dropout · classe prédite : Dropout · destinataire : un lecteur non spécialiste, sans profil particulier

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Graduate">
Pour que le modèle prédise Graduate, il faudrait changer :
- UE validées au S2 : 0 -> 5
- Moyenne au S2 (sur 20) : 0 -> 12.7
</contrefactuel>
```

**Explication à noter**

Le modèle prédit un décrochage (Dropout) pour cet étudiant, avec une probabilité de 0,91, contre 0,07 pour « toujours inscrit » et 0,02 pour « diplômé ».

Il s'agit d'une estimation du modèle, pas d'un verdict. Sur 1 328 étudiants jamais vus pendant l'entraînement, le modèle détecte 71 % des décrocheurs et, quand il prédit un décrochage, il a raison dans 84 % des cas.

D'après l'explication fournie, les leviers principaux concernent le semestre 2 : l'étudiant y a 0 unité d'enseignement (UE) validée sur 5 inscrites et une moyenne de 0/20 (0 UE validée et 0/20 aussi au semestre 1). Le scénario alternatif fourni indique que, pour que le modèle prédise « diplômé », il faudrait passer à 5 UE validées au S2 et à une moyenne de 12,7/20 au S2.

Piste d'action suggérée par le modèle : concentrer l'accompagnement sur la validation des UE du S2 et l'amélioration des résultats à ce semestre. Certaines informations sont inconnues (diplômes et professions des parents), donc elles ne peuvent pas être interprétées ici.


---

## A30 (instance E02)

Classe réelle : Dropout · classe prédite : Dropout · destinataire : un étudiant

**Sortie XAI de référence**

```
<contrefactuel classe_cible="Graduate">
Pour que le modèle prédise Graduate, il faudrait changer :
- UE validées au S1 : 3 -> 5
- UE validées au S2 : 3 -> 5
</contrefactuel>
```

**Explication à noter**

Voici ce que montre l'estimation du modèle pour ton parcours. C'est une simple indication et en aucun cas un verdict ou une certitude.

Ce qui pèse le plus dans cette situation, ce sont tes résultats des semestres précédents. Tu as validé 3 unités d'enseignement sur 5 à chaque semestre. Le modèle indique que pour obtenir ton diplôme, il faudrait viser à valider la totalité de tes cours (5 sur 5). 

Pour t'aider à progresser, voici des pistes d'action réalistes :
- Parle rapidement à ton enseignant référent pour faire le point sur tes difficultés et trouver un soutien adapté.
- Concentre-toi sur tes cours à venir pour valider un maximum d'unités d'enseignement lors des prochaines sessions.

Garde en tête qu'il ne s'agit que d'une estimation mathématique, et non d'un destin figé !
