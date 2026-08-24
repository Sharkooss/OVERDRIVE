# BLOCKOUT — `L_W1_01_Ignition`

> **v3 — replié, peu de pentes, deux ascensions au wall jump.**
> v1 : ligne droite de 59 400 uu. v2 : replié en Z, 129 050 uu. **v3 (validée par Louis)** :
> moins de pentes, et **+1 800 uu de dénivelé positif gagnés au wall jump**.
>
> Fichier : `Content/OVERDRIVE/Levels/W1/L_W1_01_Ignition.umap`
> Script de construction : `Saved/j15_blockout.py` (gitignoré) — **il fait autorité sur les
> coordonnées**, ce document en est le miroir lisible.

---

## 0. Repère et conventions

| | |
|---|---|
| Forme | **Z replié sur 4 branches**, 3 virages à 90° + 2 décrochages à 45° |
| Développé | **132 250 uu** (v1 : 59 400 — **×2.23**) |
| Empreinte | X `0 → 84 000` · Y `0 → 34 800` · Z `+500 → −1 600` |
| Origine | `PlayerStart (400, 1 600, 100)`, `Yaw = 0` |
| Snap | **50 uu** translation · **15°** rotation |
| Cote `Z` d'une section | **surface haute du sol** (dalles de `Z−100` à `Z`) |
| World Partition | désactivé |
| Kill volume | `Z = −3 000`, empreinte `X −2 000 → 86 000` · `Y −2 000 → 36 800` |

**Pivots et orientations — mesurés dans le moteur, pas lus dans la doc :**

| Module | Bornes locales relevées | Pivot |
|---|---|---|
| `Floor_1600` | `(0,0,0) → (1600, 1600, 100)` | coin |
| `Ramp_1600x400` | `(0,0,0) → (1600, 800, 400)` | coin |
| `WallRide_3200` | `(0,0,0) → (3200, 100, 1600)` | coin |
| `Wall_800` | `(0,0,0) → (800, 100, 800)` | coin |
| `Platform_800` | `(0,0,0) → (800, 800, 100)` | coin |
| `Edge_800` | `(0,0,0) → (800, 100, 50)` | coin |
| `Pillar_200` | `(−100,−100,0) → (100, 100, 800)` | bas-centre |
| `Arch_1600` | `(−200,−900,0) → (200, 900, 2000)` | bas-centre |

> **Sens de montée de la rampe, mesuré par trace physique** (5 points) : `Ramp_1600x400` monte de
> `Z` à `Z+400` sur `local X 0 → 1600`, linéairement (25 uu à X=100, 375 uu à X=1500).
> Une rampe **descendante** vers `+X` se pose donc à son extrémité basse en **`Yaw 180`**.

---

## 1. Ce qui change par rapport à la v2

### 1.1 Deux fois moins de pentes
La v2 posait **8 rampes descendantes** (une par speed space, `§4.1` les exige). La v3 n'en garde que
**2 zones** :
- la rampe d'introduction `S2` — la seule leçon de pente du niveau ;
- la descente de la `FINAL RUN` — 3 rampes en série, c'est la récompense.

Partout ailleurs, la perte d'altitude se fait par **décroché sec de 400 uu** (`S4`, `S7`, `S11`, `S14`).

> **Le décroché n'est pas un pis-aller, il fait deux choses qu'une rampe ne fait pas.**
> (1) Il ne coûte aucune vitesse — pas de changement de friction, pas d'angle de sol.
> (2) Il met le joueur en **`MOVE_Falling`**, ce qui est la condition d'accroche du wall ride
> (`SPEC_MOVEMENT §9.1`, rappelée en `§4.4` : *« le corridor doit être précédé d'un déclencheur
> d'envol »*). Les décrochés qui précèdent les deux ascensions sont donc **fonctionnels**, pas
> décoratifs.
>
> ⚠️ **Écart assumé à `§4.1`**, qui impose « au moins 1 rampe descendante » par Speed Space.
> Le décroché remplit la même fonction (gagner de la vitesse en descendant) et sert le wall ride.
> Demande explicite de Louis.

### 1.2 Deux ascensions au wall jump — `+1 800 uu`

> **Le chiffre de `SPEC_LEVELDESIGN §2.4` était faux.** Il annonce un wall jump à **+136 uu**,
> calculé sur `WallJump_ZVelocity = 800`. Or **`D48` a porté cette clé à `1200` au J6** et §2.4
> n'a jamais suivi. La vraie hauteur est :
>
> ```
> h = WallJump_ZVelocity² / (2 × g_eff) = 1200² / (2 × 2352) = 306 uu
> t_air = 2 × 1200 / 2352 = 1.02 s
> ```
>
> **+306 uu par wall jump**, pas 136. C'est ce qui rend une ascension jouable — et c'est corrigé
> dans `SPEC_LEVELDESIGN §2.1` / `§2.4`.

Et une coïncidence qui n'en est pas une : `WallJump_AwayVelocity = 1000` sur un écartement de
**1 000 uu** (`07_TUNING §17`, valeur de référence validée au J6) fait traverser le couloir en
**~1.0 s**, soit exactement le temps de vol. **Le joueur arrive sur le mur d'en face au sommet de
sa courbe.** Les deux clés ont été tunées séparément et se rejoignent : c'est ce rythme qui définit
la géométrie des deux puits.

| | Section | Chute d'entrée | Puits | Écartement | Sauts | Gain |
|---|---|---|---|---|---|---|
| **ASCENSION #1** | S9 | 400 uu (`Z −1 200` → fosse `−1 600`) | `6 400 × 1 000 × 1 600` | 1 000 | **3** | **+800** |
| **ASCENSION #2** | S13 | 400 uu (`Z −800` → fosse `−1 200`) | `9 600 × 1 000 × 1 600` | 1 000 | **4** | **+1 000** |

Longueur des puits : le joueur **conserve sa vitesse le long du mur** pendant le saut. À ~2 000 uu/s
et 1.02 s de vol, chaque saut le porte **~2 000 uu vers l'avant** — d'où 6 400 uu pour 3 sauts et
9 600 uu pour 4. Murs : `SM_Module_WallRide_3200` scale X ×2 et ×3, preset `OD_WallRideSurface`.

**Chaque puits a un escalier de secours** (`§4.3` : toute épreuve a une solution Safe et une Speed,
et `10_DoD §5` : *« il se termine sans blocage possible »*). Marches de **≤ 150 uu** (`§2.4`,
rebord confortable) le long d'une paroi, hors des murs de wall ride : 8 marches pour `S9`,
10 pour `S13`. Long et ennuyeux **exprès** — c'est ce qui rend le wall jump désirable.

> ⚠️ **Écart assumé à `§7` et `§4.5`** : la table de la courbe d'apprentissage donne le wall ride
> comme **nouveau en L3** et la verticalité comme **nouvelle en L4**. Les deux arrivent ici en L1,
> sur demande de Louis. La ligne `L1` de `§7` est mise à jour en conséquence. `§4.5` limite une
> Vertical Section à 4 paliers ; les escaliers de secours en comptent 8 et 10 — ce sont des
> **voies de repli**, pas la ligne prévue.

---

## 2. La ligne médiane

| Point | `(X, Y)` | Z | Cap sortant | Virage |
|---|---|---|---|---|
| P0 | `(400, 1 600)` | 0 | E | départ |
| P1 | `(25 600, 1 600)` | −800 | SE | **45° droite** (pad `T1`) |
| P2 | `(28 800, 4 800)` | −800 | E | — |
| P3 | `(32 800, 4 800)` | −800 | — | entrée `COMBAT #1` |
| P4 | `(34 400, 8 000)` | −800 | S | **90° droite, dans l'arène** |
| P5 | `(34 400, 30 000)` | −400 | — | entrée `COMBAT #2` |
| P6 | `(36 800, 33 200)` | −400 | E | **90° gauche, dans l'arène** |
| P7 | `(54 000, 33 200)` | −800 | NE | **45° gauche** (pad `T2`) |
| P8 | `(57 200, 30 000)` | −800 | E | — |
| P9 | `(79 200, 30 000)` | −200 | — | entrée `COMBAT #3` |
| P10 | `(81 600, 27 600)` | −200 | N | **90° gauche, dans l'arène** |
| P11 | `(81 600, 9 600)` | −1 400 | — | `BP_LevelEndTrigger` |

---

## 3. Les 17 sections

### Branche 1 — cap E, couloir `Y 0 → 3 200`

| # | Section | X | Long. | Z | Grunts |
|---|---|---|---|---|---|
| S1 | START (larg. 1 600, `Y 800→2 400`) | 0 → 6 400 | 6 400 | 0 | **1** |
| S2 | INTRO — **rampe** + gap 600 | 6 400 → 12 800 | 6 400 | 0 → −400 | 0 |
| S3 | COMBAT #0 | 12 800 → 16 000 | 3 200 | −400 | **2** |
| S4 | SPEED SPACE #1 — **décroché** | 16 000 → 25 600 | 9 600 | −400 → −800 | 0 |
| T1 | **pad 45° droite** | 25 600 → 28 800 | 4 525 | −800 | 0 |

### Branche 1b — cap E, couloir `Y 3 200 → 6 400`

| # | Section | X | Long. | Z | Grunts |
|---|---|---|---|---|---|
| S5 | MOVEMENT #1 — gaps 600/800 + **raccourci A** | 28 800 → 32 800 | 4 000 | −800 | 0 |
| S6 | **COMBAT #1 — virage 90° D** (`Y 3 200→8 000`) | 32 800 → 37 600 | 4 800 | −800 | **4** |

### Branche 2 — cap S, couloir `X 32 800 → 36 000`

| # | Section | Y | Long. | Z | Grunts |
|---|---|---|---|---|---|
| S7 | MOVEMENT #2 — gaps 600/1 200 + **raccourci B** + **décroché** | 8 000 → 15 200 | 7 200 | −800 → −1 200 | 0 |
| S8 | SPEED SPACE #2 | 15 200 → 22 400 | 7 200 | −1 200 | 0 |
| S9 | **ASCENSION #1** — 3 wall jumps | 22 400 → 28 800 | 6 400 | −1 200 → **−400** | 0 |
| S9b | palier de sortie | 28 800 → 30 000 | 1 200 | −400 | 0 |
| S10 | **COMBAT #2 — virage 90° G** (`X 32 000→36 800`) | 30 000 → 34 800 | 4 800 | −400 | **4** |

### Branche 3 — cap E, couloir `Y 31 600 → 34 800`

| # | Section | X | Long. | Z | Grunts |
|---|---|---|---|---|---|
| S11 | SPEED SPACE #3 — **décroché** | 36 800 → 48 000 | 11 200 | −400 → −800 | 0 |
| S12 | MOVEMENT #3 — gaps 800/1 200 | 48 000 → 54 000 | 6 000 | −800 | 0 |
| T2 | **pad 45° gauche** | 54 000 → 57 200 | 4 525 | −800 | 0 |

### Branche 3b — cap E, couloir `Y 28 400 → 31 600`

| # | Section | X | Long. | Z | Grunts |
|---|---|---|---|---|---|
| S13 | **ASCENSION #2** — 4 wall jumps | 57 200 → 66 800 | 9 600 | −800 → **+200** | 0 |
| S14 | SPEED SPACE #4 + **raccourci C** + **décroché** | 66 800 → 79 200 | 12 400 | +200 → −200 | 0 |
| S15 | **COMBAT #3 — virage 90° G** (`Y 27 600→32 400`) | 79 200 → 84 000 | 4 800 | −200 | **4** |

### Branche 4 — cap N, couloir `X 80 000 → 83 200`

| # | Section | Y | Long. | Z | Grunts |
|---|---|---|---|---|---|
| S16 | SPEED SPACE #5 | 27 600 → 18 000 | 9 600 | −200 | 0 |
| S17 | FINAL RUN — **3 rampes** | 18 000 → 9 600 | 8 400 | −200 → −1 400 | **1** |

**Total : 132 250 uu · 16 Grunts · ~98 s en run propre.**

---

## 4. Profil d'altitude

```
   0 ──rampe S2──▶ −400 ──décroché S4──▶ −800 ─────────────▶ −800
                                                              │
                                          décroché S7 ────────▼ −1 200
                                                              │
                          ASCENSION #1 · 3 wall jumps ────────▲ −400   (+800)
                                                              │
                                          décroché S11 ───────▼ −800
                                                              │
                          ASCENSION #2 · 4 wall jumps ────────▲ +200   (+1 000)
                                                              │
                                          décroché S14 ───────▼ −200
                                                              │
                                    3 rampes FINAL RUN ───────▼ −1 400
```

| | |
|---|---|
| Dénivelé **positif**, entièrement au wall jump | **+1 800 uu** |
| Dénivelé négatif par **rampe** | −1 600 uu (2 zones) |
| Dénivelé négatif par **décroché** | −1 600 uu (4 décrochés de 400) |
| Altitude finale | −1 400 |

---

## 5. Les 7 gaps  *(cotes finales, mesurees dans le niveau construit)*

| Section | Position | Taille | Vitesse requise (`§2.3`) |
|---|---|---|---|
| S2 | `X 10 400 → 11 000` | 600 | 1 100 uu/s — franchissable en marchant |
| S5 | `X 30 000 → 30 600` | 600 | 1 100 uu/s |
| S5 | `X 32 000 → 32 800` | 800 | 1 500 uu/s (sprint) |
| S7 | `Y 10 100 → 10 700` | 600 | 1 100 uu/s |
| S7 | `Y 12 700 → 13 900` | 1 200 | 2 250 uu/s |
| S12 | `X 49 600 → 50 400` | 800 | 1 500 uu/s |
| S12 | `X 52 000 → 53 200` | 1 200 | 2 250 uu/s |

**Aucun gap obligatoire au-dessus de 1 200 uu.** Le seul 1 600 du niveau est sur le raccourci C,
optionnel. Tous les bords portent `SM_Module_Edge_800` (50 uu = `MaxStepHeight`).

## 6. Les 3 raccourcis

| | Section | Pattern | Géométrie | Gain |
|---|---|---|---|---|
| **A** | S5 | A — High Line | `Y 6 400→7 200`, `X 28 800→32 800`, `Z −500` (+300, 2 marches de 150). Évite les 2 gaps. | ~1.2 s |
| **B** | S7 | A — High Line | `X 36 000→36 800`, `Y 8 800→14 400`, `Z −500`. Évite le gap 1 200 et le décroché. | ~1.5 s |
| **C** | S14 | B — The Gap | `Y 27 600→28 400`, `X 68 000→77 000`, `Z +500`, coupé par un **gap de 1 600** à `X 71 000→72 600`. Saut+dash → 1 300 uu/s. **Le seul endroit où le dash paye.** | ~1.8 s |

Aucun ennemi sur aucun des trois (`§6`).

## 7. Arènes et checkpoints

Les 3 arènes font `4 800²` et portent chacune les 4 exigences de `§4.2` : mur slammable sur la face
opposée à la sortie (800–1 200 uu derrière le groupe), **2ᵉ altitude à +300** (2 marches de 150 —
pas de rampe), 2 sorties, couverture (`Pillar_400` ×2 + `Block_200` ×2), et une ligne de traversée
intérieure qui ne croise aucun ennemi.

| Checkpoint | Où | Temps |
|---|---|---|
| **#1** | entrée `S5`, `X 28 800` — juste avant le 1ᵉʳ cluster de gaps | ~28 s |
| **#2** | entrée `S12`, `X 48 000` — juste avant le 2ᵉ cluster | ~72 s |

Placés là où on **meurt** (les gaps au-dessus du vide), pas là où on peine : les fosses des deux
ascensions ont un sol et un escalier, on n'y meurt jamais.

---

## 8. Budget de temps

| Bloc | Distance | Durée |
|---|---|---|
| Course (12 sections + 2 pads) | 101 450 uu | ~57 s |
| 2 ascensions au wall jump | 16 000 uu | ~8 s |
| 3 arènes de 4 Grunts + virage | 14 400 uu | ~39 s |
| **Total run propre** | **132 250 uu** | **~98 s** ✅ `§7` vise 90–110 s |

---

## 9. Écarts assumés à la doc

| # | Écart | Source | Raison |
|---|---|---|---|
| 1 | Wall ride / wall jump **et** verticalité arrivent en **L1** | `§7` (L3 et L4) | demande de Louis — la table `§7` est mise à jour |
| 2 | Speed Spaces sans rampe descendante (décrochés à la place) | `§4.1` | demande de Louis (« moins de slopes ») ; le décroché arme `MOVE_Falling`, requis par `§4.4` |
| 3 | Escaliers de secours à 8 et 10 paliers | `§4.5` (max 4) | ce sont des voies de repli, pas la ligne prévue |
| 4 | **16 Grunts** | `§7` (12) | niveau 2.23× plus long |
| 5 | **3 raccourcis** | `§7` (2) | densité en baisse, pas en hausse |
| 6 | **2 checkpoints** | `§9.2` (L1 = 1) | run de 98 s |
| 7 | Cotes ramenées sur la grille **1 600** | `§7` (1 200 / 2 400) | grille du kit |
| 8 | Construit **directement en modules**, sans passe de boxes grises | `§10.2` étape 2 | le kit est complet ; l'étape 9 devient sans objet |
| 9 | `h_walljump` corrigé **136 → 306 uu** | `§2.1` / `§2.4` | **bug de doc** : chiffre calculé sur `WallJump_ZVelocity = 800`, jamais mis à jour après `D48` |

---

## 10. Retour de playtest — 2026-08-24, Louis manche en main

> *« C'est vraiment cool […] sinon le flow du niveau est sympa »*.
> **Le squelette est validé.** Quatre reproches, tous sur des choix de conception, aucun sur la
> structure. Ils sont consignés ici avec les corrections proposées ; **rien n'est implémenté** —
> seul le chrono de debug a été livré (`§11`).

### 10.1 « Mieux différencier les murs où on peut wall ride — la petite bande ne suffit pas »

**Diagnostic — la bande n'est pas seulement trop discrète, elle est au mauvais endroit.**
Le liseré rouge des `SM_Module_WallRide_*` est une tranche horizontale à `Z 280→320`
(`SPEC_LEVELDESIGN §3`). Or **`D47` a mis `WallRide_GravityScale = 0` et `UpwardBoost = 0`** :
on s'accroche **à l'altitude où on arrive**, et dans les deux puits on traverse *toutes* les
altitudes de `−1 600` à `−400`.
**Une bande à une seule hauteur ne peut pas marquer un mur qu'on parcourt sur 1 200 uu de haut.**

| # | Correction | Coût | Effet attendu |
|---|---|---|---|
| **A1** | **Liserés verticaux** : `SM_Module_TraversalStrip_400` (400×20×20, `NoCollision`) posés **debout** contre la face du mur, `scale Z`, tous les 400–800 uu. C'est la fonction même du module (`D3` : *« on passe par là »*) | **nul** — pose de niveau, ~40 acteurs par puits | Lisible **à toute altitude**, et défile pendant le ride → lecture de la vitesse en bonus |
| **A2** | **Réserver le rouge au wall ride.** Aujourd'hui `MI_Env_Traversable` glow à **2.0** sur 26 props sur 40 (écart A de `§3.1`, jamais validé en jeu) contre 8.0 pour le wall ride. Si tout ce qui est praticable est rouge, « rouge » ne veut plus rien dire. Passer le reste en **blanc, émissif 0** | faible — 1 instance | **Le levier le plus fort et le moins cher.** Le rouge redevient un signal unique |
| **A3** | **Bandes verticales dans le mesh** : réexporter `SM_Module_WallRide_1600/3200` avec le rouge en bandes verticales pleine hauteur | moyen — Blender + réimport | Version définitive de A1, sans acteurs supplémentaires |
| **A4** | **Silhouette plutôt que couleur** : profil distinct (lèvre de 100 uu en haut et en bas). La forme se lit avant la couleur à 3 000 uu/s | moyen | Marche aussi dans l'ombre et à contre-jour, là où l'émissif sature |

**Recommandé : A2 puis A1.** Aucun des deux ne touche à Blender, et A2 seul peut suffire.

### 10.2 « Il va falloir buff les ennemis, j'ai pas l'impression qu'ils soient dérangeants »

**Diagnostic — ce n'est probablement pas un problème de statistiques.** Le Grunt frappe au contact
à 125 uu (`§8.2`) ; à ~2 000 uu/s on est hors de sa portée avant qu'il n'arme. **Il ne menace que
celui qui s'arrête.** Et `10_DoD` Test 5 a établi ce qui fait mal dans ce jeu : **la perte de
vitesse, pas les PV.** Un ennemi devient dérangeant quand il **arrive à toucher**, pas quand il
tape fort.

| # | Correction | Coût | Effet attendu |
|---|---|---|---|
| **B1** | **Placement plutôt que chiffres.** Les 16 Grunts sont dans les arènes ou sur des lignes droites. Les poser là où le joueur **doit** s'engager : réception des gaps, sortie des puits, corde intérieure des virages à 90° | nul | `§8.4` : *« un ennemi crée un choix, pas un mur »*. Sur une réception, il force à tirer avant ou à encaisser |
| **B2** | **2–3 `BP_Enemy_Shooter`** en position **latérale et surélevée** dans les Speed Spaces. Le Shooter **vise là où on va** (`§8.3`) — c'est lui qui a fait passer le Test 3 au J13, et **le seul archétype qui menace un joueur rapide** | faible — le BP existe et est validé | ⚠️ **Écart à `§7`** (L1 = Grunts uniquement). À trancher, comme le wall ride l'a été |
| **B3** | **Arènes à 6 au lieu de 4.** `§4.2` autorise 4 à 6, on est au minimum | nul | Densité ×1.5 sans changer une statistique |
| **B4** | **Statistiques** (`DA_Enemy_Grunt`, `07_TUNING §13`) : portée d'aggro et vitesse de charge **avant** les dégâts | faible | **En dernier** — c'est le levier qui casse le plus facilement l'équilibre validé au J13 |

**Recommandé : B1 + B3 d'abord** (gratuits, réversibles), **B2 si tu acceptes l'écart à `§7`**.

### 10.3 « Les sections wall jump / escalier, c'est un peu boring — personne va prendre l'escalier »

**Il a raison, et c'est mon erreur.** L'escalier existait pour satisfaire `10_DoD §5`
(*« se termine sans blocage possible »*). Mais il fait de l'ascension un **binaire : le truc cool,
ou le truc chiant pendant 15 s.** C'est la pire structure possible — **le joueur qui rate est puni
deux fois.**

| # | Correction | Coût | Effet attendu |
|---|---|---|---|
| **C1** | **Boucle de reprise à la place de l'escalier.** Le fond de fosse devient un entonnoir court qui **ramène à l'entrée du puits**. Rater coûte **~2 s et un nouvel essai** au lieu de 15 s d'escalier. `10_DoD §5` reste satisfait : on n'est jamais bloqué, on retente | faible — retire 18 `Platform_800`, ajoute ~6 acteurs | **La correction la plus importante des quatre.** Transforme une punition en une reprise |
| **C2** | **Murs en escalier** au lieu de deux plans parallèles plats — bases décalées en Z, comme la zone F du sandbox (`SPEC_MOVEMENT §13.2`) | faible — pose de niveau | Chaque saut vise une **cible distincte**. Le puits devient une lecture, pas une répétition |
| **C3** | **Écartement variable** sur la longueur (1 000 → 1 200) | nul | Casse la monotonie de 3–4 sauts identiques |
| **C4** | **Récompenser la montée propre** : une sortie haute qui saute la section suivante, accessible seulement en enchaînant sans toucher le fond | moyen | Donne une raison de **bien** le faire, pas seulement de le faire |

**Recommandé : C1 impérativement, puis C2.**

### 10.4 « Les petites sections en hauteur (fast way), c'est vraiment pas intéressant »

**Il a raison aussi.** Les raccourcis **A** et **B** sont tous deux du **Pattern A** (`§6.2`,
*The High Line*) : une plateforme parallèle **300 uu plus haut**, collée à la ligne principale,
sans obstacle, pour **~1.2–1.5 s**. Aucun risque, aucun spectacle, aucune raison d'y aller.

| # | Correction | Coût | Effet attendu |
|---|---|---|---|
| **D1** | **Les remplacer par des `Wall Cut` (`§6.4`, Pattern C) aux trois virages à 90°.** Un mur `OD_WallRideSurface` sur la corde du virage permet de **couper la diagonale de l'arène en wall ride** : `4 800 × (2 − √2) ≈ 2 800 uu`, soit **~1.4 s**, contre un vrai risque | faible — 1 mur par virage | **Trois problèmes réglés d'un coup** : le raccourci devient intéressant, le virage devient intéressant, et le wall ride est **enseigné avant** les ascensions (aujourd'hui il surgit d'un coup à 50 s) |
| **D2** | Si on garde une *High Line*, la rendre **franchement plus haute et plus courte** : +800 uu au lieu de +300, atteinte au wall jump, avec un gap. Un raccourci doit **coûter une mécanique**, pas une marche | faible | Un raccourci qu'on remarque |
| **D3** | Garder le **raccourci C** tel quel : seul des trois à avoir une vraie porte (gap de 1 600, dash obligatoire). Non critiqué | — | — |

**Recommandé : D1.** La proposition la plus rentable du lot.

### 10.5 Ordre de traitement proposé

1. **C1** — boucle de reprise à la place des escaliers *(corrige le pire ressenti)*
2. **D1** — Wall Cuts aux 3 virages *(règle 10.4 et prépare 10.3)*
3. **A2 + A1** — le rouge redevient un signal unique, et il devient vertical
4. **B1 + B3** — placement et densité des ennemis
5. **B2 · B4 · C2 · A3** — selon ce que les quatre premiers auront changé

---

## 11. `BP_Debug_LevelTimer` — chrono temporaire *(livré le 2026-08-24)*

`Content/OVERDRIVE/Dev/BP_Debug_LevelTimer` — **acteur sans composant**, 58 nœuds, 1 événement.
Posé dans le niveau (dossier `ZZ_Markers`).

| | |
|---|---|
| Ligne de départ | `X = 1 000` — juste devant le `PlayerStart`, avant le premier Grunt |
| Ligne d'arrivée | `X > 79 000` **ET** `Y < 11 200` — la garde en X écarte l'arène 3, seul autre endroit à `X > 79 000`, mais qui vit à `Y > 27 600` |
| Remise à zéro | dès qu'on repasse **derrière** la ligne de départ |
| Affichage | `PrintString` avec un **`Key` constant** → une seule ligne stable en haut à gauche, **sans widget UMG** |

> **Pourquoi une remise à zéro et pas un simple `BeginPlay`** : le restart `R` **ne recharge pas le
> niveau** (`§9.4` — `SetActorLocation` + reset, jamais `OpenLevel`). L'acteur n'est donc jamais
> recréé, et un chrono sans reset resterait figé sur `ARRIVEE` après la première run.

**Vérifié en PIE, 4 mesures discriminantes** (arbre de décision écrit avant le test, `R12`) :

| Étape | Attendu | Mesuré |
|---|---|---|
| Au spawn (`X = 400`, derrière la ligne) | 0, arrêté | `bRunning=False, elapsed=0` ✅ |
| Téléporté à `X = 5 000`, +1.5 s puis +1 s | démarre **et** accumule | `1.667` → `3.000` ✅ |
| Téléporté sur la ligne d'arrivée | s'arrête et **se fige** | `3.667`, **identique 1 s plus tard** ✅ |
| Retour derrière le départ | tout à zéro | `bRunning=False, bFinished=False, elapsed=0` ✅ |

**À retirer** quand `BPC_ScoreManager` arrivera au J18 : c'est lui qui portera le chrono réel.

---

## 12. Itération 1 — appliquée puis 🔴 **ANNULÉE** le 2026-08-24

> **Cette section décrit un état du niveau qui N'EXISTE PLUS.** Elle est conservée parce que
> l'analyse et les cotes restent bonnes, mais **rien de ce qui suit n'est dans le niveau**.
>
> Retour de Louis après l'itération : *« t'as déconné, reviens à la version de la map juste avant
> tes modifs, là y'a plus rien qui va »*. Le niveau est revenu à son état d'avant
> (`Saved/j15_restore.py`) : **442 acteurs, 16 Grunts, 25 dossiers**, meshes remis sur
> `MI_Env_Traversable`. Vérifié par **51/51 sondes de cote** et relecture des matériaux.
>
> **Ce qui a échoué n'est pas le contenu, c'est la méthode.** Quatre changements structurels
> enchaînés sans un seul test entre eux — dont deux qui touchent la géométrie jouable et un qui
> modifie des **assets partagés avec le sandbox**. `R4` prescrit *prototype → test → c'est fun ?*
> et `R10` interdit d'empiler avant retour. Un playtest après `C1` seul aurait coûté 5 minutes.
>
> **À reprendre un par un, avec un test entre chaque.** L'ordre de `§10.5` reste le bon.

> Script : `Saved/j15_iter1.py` (gitignoré), une fonction par étape — rejouable si on reprend.
> État atteint à l'époque : 489 acteurs, 28 dossiers, 22 Grunts. **Jamais joué.**

### 12.1 C1 — la fosse devient une reprise, plus une punition

**Les 20 marches d'escalier des deux puits sont supprimées.** À la place :

| Ajout | Où | Rôle |
|---|---|---|
| `Ramp_800x400` de retour | `S9` à `(35 000, 23 200, −1 600)` `Yaw 270` · `S13` à `(58 000, 31 400, −1 200)` `Yaw 180` | remonte les 400 uu du fond de fosse au palier d'entrée |
| `Wall_800` de fond | `S9` à `Y 28 800` · `S13` à `X 66 800` | sans lui, atteindre le bout du puits par le bas = **chute dans le vide** |

**Ce que j'avais raté en concevant l'escalier** : la fosse permettait **déjà** de retenter. On y
court, on saute, et `BPC_WallRide` retrace dès qu'on est en `MOVE_Falling` (`SPEC_MOVEMENT §9.1`).
Il ne manquait que de quoi **revenir à l'entrée**. L'escalier résolvait un problème qui n'existait
pas, et en créait un vrai : un choix qui n'en est pas un.

### 12.2 D1 — deux voies de wall ride, deux cordes, et une arène qui n'en méritait pas

**Les raccourcis A et B sont supprimés** (15 acteurs). Remplacés par :

| | Où | Tremplin | Pourquoi ça marche |
|---|---|---|---|
| **Voie de wall ride S5** | `WallRide_3200` à `(28 800, 6 400, −800)` | **le gap de 600 déjà présent** | Gratuit : le gap arme déjà `MOVE_Falling`. **Le wall ride s'apprend à 28 s**, contre 50 s avant |
| **Voie de wall ride S7** | `(36 100, 9 600, −800)` `Yaw 90` | idem | renforce la leçon avant l'ascension |
| **Corde wall cut, arène 2** | `(34 400, 31 600, −400)` `Yaw 45` | plateau de 2 marches, `X 33 600→35 200` | coupe la diagonale : **5 600 → 3 394 uu**, ~1.1 s |
| **Corde wall cut, arène 3** | `(80 800, 30 000, −200)` `Yaw −45` | plateau de 2 marches, `X 79 200→80 800` | **4 800 → 3 394 uu**, ~0.7 s |

> **L'arène 1 ne reçoit pas de corde, et c'est une décision mesurée.** Son entrée (face ouest) et
> sa sortie (face sud) sont sur des faces **adjacentes et proches** : le trajet en L y fait
> `1 600 + 3 200 = 4 800 uu`, et la meilleure corde à 45° en fait **4 525**. Gain : **275 uu**,
> soit 0.14 s. Poser un mur pour ça serait de la décoration.

### 12.3 A2 + A1 — le rouge redevient un signal, et il passe à la verticale

**Ce que la mesure a corrigé dans mon propre diagnostic** : j'avais accusé les 40 props de ville
(`§3.1` écart A). **Ce niveau n'utilise aucun prop.** Le vrai coupable, lu sur les meshes :

| Module | Portait | Compte dans le niveau |
|---|---|---|
| `Platform_800` / `Platform_400` | `MI_Env_Traversable` (rouge, 2.0) | **~100 acteurs** — tous les plateaux d'arène, tous les raccourcis, tous les escaliers |
| `Ramp_1600x400` / `Ramp_800x400` | `MI_Env_Traversable` | 8 acteurs |
| `WallRide_3200` | `MI_Env_WallRide` (rouge, 8.0), **bande de 40 uu à `Z 300`** | 8 murs |

Le mur de wall ride ne se distinguait donc que par **8 contre 2**, sur une bande de 40 uu de haut,
au milieu d'une centaine de surfaces rouges. Correctifs :

1. `Platform_800/400` et les 2 rampes → **`MI_Env_White_Structure`**. Dans ce niveau, **plus rien
   n'est rouge-traversal sauf le wall ride**.
2. `TraversalStrip_400` → **`MI_Env_WallRide`** (8.0) : il devient *le* marqueur.
3. **56 liserés posés debout** (`pitch −90`, `scale X ×4` = 1 600 uu de haut), tous les 800 uu, sur
   les 8 surfaces de wall ride — les 4 murs des puits, les 2 voies, les 2 cordes.

> **Le vertical n'est pas un choix esthétique.** `D47` a mis `WallRide_GravityScale = 0` et
> `UpwardBoost = 0` : on s'accroche **à l'altitude où on arrive**, et dans un puits on parcourt
> **toutes** les cotes de −1 600 à −400. **Une bande à une seule hauteur ne peut pas marquer un mur
> qu'on traverse sur 1 200 uu de haut.** C'était le vrai défaut, pas la taille de la bande.

⚠️ **Changement global** : les matériaux sont posés sur les **assets mesh**, donc `L_Sandbox_Movement`
est affecté aussi. C'est voulu — la règle « rouge = wall ride » doit valoir partout.

### 12.4 B1 + B3 — placement d'abord, densité ensuite, statistiques jamais

**16 → 22 Grunts.** `6 par arène` (le plafond de `§4.2`), dont **2 posés sur la réception d'entrée**
de chaque arène. **Aucune statistique touchée.**

> **Pourquoi pas les statistiques.** Le Grunt frappe au contact à **125 uu** (`§8.2`) : à 2 000 uu/s
> on est hors de portée avant qu'il n'arme. Il ne menace que celui qui s'arrête. Et le **Test 5** a
> établi ce qui fait mal dans ce jeu : **la perte de vitesse, pas les PV**. Le levier utile est donc
> de lui donner **l'occasion de toucher** — d'où les réceptions d'entrée — pas de le faire taper
> plus fort. `B4` (aggro, vitesse de charge) reste en réserve, et casserait l'équilibre validé au J13.

### 12.5 Ce que la mesure a attrapé

| Sonde | Trouvaille |
|---|---|
| 18 sondes ciblées | **1 vrai défaut** : un `Pillar_400` de couverture **traversait le tremplin** du wall cut de l'arène 2 → déplacé en `(33 000, 32 400)` |
| — | un **garde-corps manquant** au bout de la voie S5 (`X 32 000→32 800`) → posé |
| Balayage 661 points | **0 trou.** Les 11 « marches » relevées sont toutes des obstacles voulus : 2 arches de checkpoint, 6 piliers, 1 bloc de couverture, **et les 2 nouvelles cordes** |
| Écartement des puits | 500 uu de chaque côté de l'axe → **1 000 exact**, inchangé |

### 12.6 Ce qui n'a pas été fait

- **`B2` — les 2 à 3 Shooters** : demande un arbitrage (`§7` donne L1 = Grunts uniquement).
  C'est pourtant **le seul archétype qui menace un joueur rapide** : il vise là où on **va**
  (`§8.3`), et c'est lui qui a fait passer le Test 3 au J13.
- **`C2` — murs de puits en escalier** (bases décalées en Z) : à faire seulement si `C1` ne suffit pas.
- **`A3` — bandes verticales dans le mesh** : les 56 liserés posés en font office ; ne réexporter
  que si le nombre d'acteurs devient un problème.
- **Aucun pixel vu.** Ni le nouveau contraste rouge/blanc, ni les liserés verticaux.
