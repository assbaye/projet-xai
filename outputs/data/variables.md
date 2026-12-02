|   n | variable                                     | type      | groupe             | plage                                  | signification                                             |
|----:|:---------------------------------------------|:----------|:-------------------|:---------------------------------------|:----------------------------------------------------------|
|   1 | Marital_status                               | nominale  | démographie        | 6 modalités observées (codes 1–6)      | État civil                                                |
|   2 | Application_mode                             | nominale  | parcours antérieur | 18 modalités observées (codes 1–57)    | Voie d'admission (phase, contingent, transfert...)        |
|   3 | Application_order                            | numérique | parcours antérieur | 0 – 9                                  | Rang du vœu (0 = premier choix, 9 = dernier)              |
|   4 | Course                                       | nominale  | parcours antérieur | 17 modalités observées (codes 33–9991) | Filière suivie                                            |
|   5 | Daytime_evening_attendance                   | binaire   | parcours antérieur | 0 / 1 (0 = soir, 1 = journée)          | Cours en journée (1) ou le soir (0)                       |
|   6 | Previous_qualification                       | nominale  | parcours antérieur | 17 modalités observées (codes 1–43)    | Diplôme obtenu avant l'entrée                             |
|   7 | Previous_qualification_grade                 | numérique | parcours antérieur | 95 – 190                               | Note du diplôme précédent (sur 200)                       |
|   8 | Nationality                                  | nominale  | démographie        | 21 modalités observées (codes 1–109)   | Nationalité                                               |
|   9 | Mothers_qualification                        | nominale  | socio-économique   | 29 modalités observées (codes 1–44)    | Niveau de diplôme de la mère                              |
|  10 | Fathers_qualification                        | nominale  | socio-économique   | 34 modalités observées (codes 1–44)    | Niveau de diplôme du père                                 |
|  11 | Mothers_occupation                           | nominale  | socio-économique   | 32 modalités observées (codes 0–194)   | Profession de la mère                                     |
|  12 | Fathers_occupation                           | nominale  | socio-économique   | 46 modalités observées (codes 0–195)   | Profession du père                                        |
|  13 | Admission_grade                              | numérique | parcours antérieur | 95 – 190                               | Note d'admission (sur 200)                                |
|  14 | Displaced                                    | binaire   | démographie        | 0 / 1 (0 = non, 1 = oui)               | Étudiant déplacé (loin du domicile familial)              |
|  15 | Educational_special_needs                    | binaire   | démographie        | 0 / 1 (0 = non, 1 = oui)               | Besoins éducatifs particuliers                            |
|  16 | Debtor                                       | binaire   | socio-économique   | 0 / 1 (0 = non, 1 = oui)               | Débiteur envers l'établissement                           |
|  17 | Tuition_fees_up_to_date                      | binaire   | socio-économique   | 0 / 1 (0 = non, 1 = oui)               | Frais de scolarité à jour                                 |
|  18 | Gender                                       | binaire   | démographie        | 0 / 1 (0 = femme, 1 = homme)           | Genre (1 = homme, 0 = femme)                              |
|  19 | Scholarship_holder                           | binaire   | socio-économique   | 0 / 1 (0 = non, 1 = oui)               | Boursier                                                  |
|  20 | Age_at_enrollment                            | numérique | démographie        | 17 – 70                                | Âge à l'inscription (années)                              |
|  21 | International                                | binaire   | démographie        | 0 / 1 (0 = non, 1 = oui)               | Étudiant international                                    |
|  22 | Curricular_units_1st_sem_credited            | numérique | résultats S1       | 0 – 20                                 | Unités d'enseignement (UE) créditées (équivalences) au S1 |
|  23 | Curricular_units_1st_sem_enrolled            | numérique | résultats S1       | 0 – 26                                 | UE inscrites au S1                                        |
|  24 | Curricular_units_1st_sem_evaluations         | numérique | résultats S1       | 0 – 45                                 | Nombre d'évaluations passées au S1                        |
|  25 | Curricular_units_1st_sem_approved            | numérique | résultats S1       | 0 – 26                                 | UE validées au S1                                         |
|  26 | Curricular_units_1st_sem_grade               | numérique | résultats S1       | 0 – 18.875                             | Moyenne au S1 (sur 20)                                    |
|  27 | Curricular_units_1st_sem_without_evaluations | numérique | résultats S1       | 0 – 12                                 | UE sans évaluation au S1                                  |
|  28 | Curricular_units_2nd_sem_credited            | numérique | résultats S2       | 0 – 19                                 | UE créditées (équivalences) au S2                         |
|  29 | Curricular_units_2nd_sem_enrolled            | numérique | résultats S2       | 0 – 23                                 | UE inscrites au S2                                        |
|  30 | Curricular_units_2nd_sem_evaluations         | numérique | résultats S2       | 0 – 33                                 | Nombre d'évaluations passées au S2                        |
|  31 | Curricular_units_2nd_sem_approved            | numérique | résultats S2       | 0 – 20                                 | UE validées au S2                                         |
|  32 | Curricular_units_2nd_sem_grade               | numérique | résultats S2       | 0 – 18.5714                            | Moyenne au S2 (sur 20)                                    |
|  33 | Curricular_units_2nd_sem_without_evaluations | numérique | résultats S2       | 0 – 12                                 | UE sans évaluation au S2                                  |
|  34 | Unemployment_rate                            | numérique | macro-économie     | 7.6 – 16.2                             | Taux de chômage national (%) l'année d'inscription        |
|  35 | Inflation_rate                               | numérique | macro-économie     | -0.8 – 3.7                             | Taux d'inflation (%) l'année d'inscription                |
|  36 | GDP                                          | numérique | macro-économie     | -4.06 – 3.51                           | Croissance du PIB (%) l'année d'inscription               |