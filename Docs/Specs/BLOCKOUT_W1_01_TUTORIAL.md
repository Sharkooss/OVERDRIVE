# BLOCKOUT — `L_W1_01_Ignition` (tutoriel)

> # ⚠️ GÉOMÉTRIE PÉRIMÉE — Louis a refait le level design lui-même le 2026-08-24
> *« j'ai tout repris le level design, là c'était une catastrophe ce que tu m'as fait, mais c'est
> pas grave j'aime bien le faire moi-même le level design. »*
>
> **Tout ce que ce document dit des cotes, des sections T0–T6 et du plan de masse ne décrit plus
> `L_W1_01_Ignition`.** Le niveau qui existe aujourd'hui est celui de Louis.
>
> **Ce qui reste vrai et utile :**
> - les **arbitrages** `D75` (pas de barrière d'arène), `D76` (la géométrie enseigne, pas un verrou)
>   et `D77` (tranchées de 150 uu) — §1 et §6.1 ;
> - les **mesures** : ouverture réelle du `Gate_Slide` = **140 uu** sur `Y 1200..2000`,
>   écartement de wall ride **1000.0**, et le tableau de portée des gaps du §2 ;
> - la raison pour laquelle `WallRide_DetectDistance = 70` interdit un mur isolé loin de l'axe.
>
> **Ne pas se servir des coordonnées.** Le générateur `Saved/j17_tutorial.py` est conservé comme
> trace, pas comme source : le relancer **écraserait le niveau de Louis**.

---

## 0. Pourquoi ce document existe

Playtest du 2026-08-24, `L_W1_01_Ignition` tel que construit au J15 : **90 s, 0 dégât reçu,
16/16 Grunts tués**. Verdict de Louis :

> *« le niveau est ok. mais comme c'est le premier niveau je pense qu'il faut qu'il agisse comme un
> tutoriel. […] on garde ce niveau pour le 2ᵉ »*

**`SPEC_LEVELDESIGN §7` disait déjà la même chose et le J15 ne l'a pas suivi.** La spec du L1
s'intitule *« Intro mouvement »* : 90–110 s, 12 ennemis, 5 beats, 2 raccourcis. Le J15 a livré
132 250 uu, 17 sections, 16 Grunts, 3 raccourcis et deux ascensions au wall jump — **2,23× le brief**.
La contradiction avait été relevée dans le journal J15 et construite quand même.

Ce document n'est donc pas un changement de scope : c'est un **retour au brief**.

### Permutation de niveaux

| Nom | Avant | Après |
|---|---|---|
| `L_W1_01_Ignition` | le niveau de 132 250 uu du J15 | **le tutoriel décrit ici** |
| `L_W1_02_Redline` | n'existe pas | **le niveau du J15, renommé** |

Les noms de `§7` tombent juste sans être forcés : *Ignition* = le démarrage ; *Redline* =
*« Grandes sections de vitesse, 110–130 s, 16 ennemis »*, soit exactement ce qui a été construit
(5 Speed Spaces, 16 Grunts, ~90 s mesurées). **Le compte de 6 niveaux ne bouge pas** — `03_SCOPE_LOCK §1`
est respecté, aucune modification de scope n'est requise.

---

## 1. Les deux arbitrages qui encadrent ce plan

### A — Pas de barrière énergétique (`P3` maintenue)

Louis a proposé de bloquer la sortie des arènes tant que tous les ennemis ne sont pas morts.
`SPEC_LEVELDESIGN §1` l'interdit nommément :

```
P3 | Rien n'arrête le joueur. Pas de porte à ouvrir, pas d'ascenseur,
   | pas de zone verrouillée « tue tout pour continuer ».
   | Le combat est SUR le chemin, pas EN TRAVERS.
```
et `§7` liste `arène fermée par un trigger` parmi les **Interdits**.

**Arbitrage de Louis, 2026-08-24 : on n'en pose pas.** Le symptôme réel — *« on traverse trop
facilement les arènes »* — vient de ce que **ne pas tuer ne coûte rien**, et ce coût est le rôle du
**score** (`J18`, demain) : les kills alimentent le rank, sauter 4 Grunts revient à renoncer au S.
On rejuge manche en main **une fois le score branché**. Si l'arène reste ignorable, on rouvre la
question avec une mesure à l'appui.

### B — Le tutoriel enseigne par la géométrie, pas par un verrou

Louis a proposé de verrouiller les mécaniques et de les débloquer une par une.
**Arbitrage de Louis, 2026-08-24 : géométrie seule.**

Raison : la séquence qu'il décrit lui-même *force déjà* chaque mécanique dans l'ordre. Un verrou
n'ajouterait rien et coûterait de modifier `BPC_Slide`, `BPC_Dash` et `BPC_WallRide` — les trois
composants qui ont demandé 5, 6 et 2 passes de refonte et qui sont validés manche en main.
`§9.1` dit déjà *« aucun tutoriel bloquant »*, et `§7` emploie la formule exacte de la méthode
retenue à propos du `Gate_Slide` du L2 : ***« le tunnel est la seule ouverture, apprentissage par
nécessité »***.

Chaque leçon est donc une **forme dont il n'existe qu'une solution**. Le joueur qui connaît déjà le
jeu peut tout enchaîner à pleine vitesse — c'est un bonus dans un jeu de score, pas un défaut.

Complément non bloquant prévu par `§9.1` : `DA_Level_*.IntroHintText`, une ligne, qui disparaît
au-dessus de 800 uu/s.

---

## 2. Les chiffres qui dimensionnent tout

Repris de `SPEC_LEVELDESIGN §2.1` / `§2.3`, tous **mesurés ou dérivés de clés `VALIDÉ`** :

```
g_effectif = 2352 uu/s²
h_saut     = 172 uu          t_air_saut = 0.765 s
h_walljump = 306 uu          t_air_wj   = 1.020 s
d_dash     = 900 uu          DÉTERMINISTE (GravityScale = 0 pendant Dash_Duration)
marge      = 0.70            appliquée à la seule phase balistique

Portée d'un saut          = V × 0.765 × 0.70
Portée d'un saut + dash   = V × 0.765 × 0.70 + 900
```

**Vitesse de référence du joueur tutoriel : `Speed_SprintCap` = 1500 uu/s.** On court par défaut
(`D25`) et un débutant ne maîtrise ni l'air strafe ni la pente : il ne dépasse pas le cap.

| | Portée sans dash | Portée avec dash |
|---|---|---|
| à 1500 uu/s | **803 uu** | **1703 uu** |
| à 2000 uu/s | 1071 uu | 1971 uu |
| à 2250 uu/s | 1205 uu | 2105 uu |

C'est ce tableau qui choisit les trois gaps du niveau, et il est reproduit ici parce qu'il est
la **preuve** que chaque leçon n'a qu'une solution.

---

## 3. Structure — 7 sections, ~45 000 uu, cible 50–65 s

Progression : **Courir → Tirer → Sauter → Slider → Wall ride → Dash → Combat → Récap.**
Un virage à 90° dans l'arène (entrée et sortie sur des faces adjacentes), le reste sur +X puis +Y.
Toutes les cotes sont sur la grille **1600** du kit ; les altitudes par pas de **400**.

| # | Section | Emprise | Leçon | Pièce qui l'impose |
|---|---|---|---|---|
| T0 | START & MOVE | X 0 → 6 400 | course, souris, **laser** | couloir 1600, 1 Grunt statique sur la ligne |
| T1 | JUMP | X 6 400 → 11 200 | saut | **gap 600** |
| T2 | SLIDE | X 11 200 → 16 000 | slide | **`Gate_Slide`**, ouverture 150 H |
| T3 | WALL RIDE | X 16 000 → 22 400 | wall ride | **gap 1600** + `WallRide_3200` longeant |
| T4 | DASH | X 22 400 → 28 800 | dash | **gap 1200**, rien d'autre |
| T5 | ARÈNE | X 28 800 → 32 000, Y 0 → 3 200 | combat, virage slidé | 4 Grunts, arène 3200² |
| T6 | RÉCAP | Y 3 200 → 16 000 | tout, enchaîné | 5 obstacles en ~12 800 uu |

### T0 — START & MOVE (6 400 uu)
Couloir **1600 de large** (`Floor_1600` ×4), murs `Wall_1600` des deux côtés, `TraversalStrip_400`
tous les 1600 (métronome de vitesse, `SPEC_ART_DIRECTION §8.1`).
`PlayerStart` à `(400, 800, 100)`, orienté +X → **2 800 uu de ligne dégagée**, au-delà des 2 000
exigés par `§9.1`.
**1 Grunt statique à X = 3 200.** C'est le beat 1 de `§7` (*« un Grunt statique à 2000 uu → le joueur
tire en marchant »*).
> ⚠️ Louis a dit *« le premier grunt ne sert à rien »* — **à propos de `Ignition`**, où G01 était posé
> dans un départ large de 4 800 qu'on traverse sans le voir. Ici il est dans un couloir de 1600, seul,
> sur la ligne : il ne peut pas être ignoré, et c'est la seule leçon de tir du niveau.
> **À confirmer par Louis** : si le verdict tient malgré le changement de contexte, on le retire et
> la leçon de tir passe dans l'arène T5.
Sortie par `Arch_1600` à X = 6 400.

### T1 — JUMP (4 800 uu) — **gap 600**
`Floor_1600` X 6 400 → 8 000, **vide X 8 000 → 8 600**, sol X 8 600 → 11 200.
600 uu = *« franchissable en marchant, personne ne rate »* (`§2.3` : 1 100 uu/s requis, le joueur
en est à 1 500). C'est un saut qu'on **ne peut pas rater**, et c'est le but : la première leçon ne
punit pas.
`Edge_800` sur les deux lèvres. **Fosse à Z = −400** avec `Ramp_800x400` de remontée → rater coûte
~2 s, jamais un blocage (`10_DoD §5`).

### T2 — SLIDE (4 800 uu) — `Gate_Slide`
2 400 uu d'élan depuis l'atterrissage de T1 (le joueur est au cap avant d'arriver).
**`SM_Module_Gate_Slide` à X = 13 600**, flanqué de deux `Wall_1600` : l'ouverture de **150 uu de
haut** est la seule voie. Aucune autre solution n'existe — c'est la définition de l'apprentissage
par nécessité.
Profondeur de la pièce : 400 uu seulement → traversée immédiate, aucun risque de softlock sous
plafond bas (`D27` pose déjà un plancher à `Speed_Walk`, `D28` interdit le saut sous plafond,
`D29` relance `TryStartSlide` chaque frame).

### T3 — WALL RIDE (6 400 uu) — **gap 1600 + mur longeant**
Le couloir se **resserre à 800** (Y 800 → 1600) sur X 16 000 → 17 600 : le joueur court collé au
mur de droite avant même que le sol disparaisse.
`SM_Module_WallRide_3200` posé en Y = 1600, de **X 16 000 à 19 200** (3 200 de long, 1 600 de haut).
**Vide X 17 600 → 19 200 (1 600 uu).** Le joueur sort du sol → `MOVE_Falling` → le mur est déjà à
portée de trace → accroche.
Traversée : 1 600 uu à 1 500 uu/s = **1,07 s**. `WallRide_MaxDuration = 0` et
`SpeedRetention = 1.0` (`D47`) → durée illimitée, vitesse strictement constante. Aucune raison
d'échouer une fois accroché.
Sans wall ride : 1 600 uu demandent **3 000 uu/s** (`§2.3`), le double du cap. **Impossible au saut.**

> **Honnêteté sur la marge** : un saut + dash porte à 1 703 uu, donc franchirait ce gap avec
> **103 uu de marge** (6 %). Ce n'est pas un trou dans la leçon : **le dash n'est enseigné qu'en T4**,
> le joueur ne l'a pas encore rencontré. Et 6 % de marge signifie qu'un joueur de retour qui tente
> le dash le ratera souvent. Alternative écartée : porter le gap à 2 400 uu le rendrait strictement
> mono-solution, mais violerait le **plafond dur de `§2.3`** (*« aucun gap obligatoire > 1600 uu »*).
> **On respecte le plafond.**

Fosse Z = −400 + rampe de remontée.

### T4 — DASH (6 400 uu) — **gap 1200, et rien d'autre**
3 200 uu d'élan plein (le joueur revient au cap après le wall ride, qui conserve exactement sa
vitesse).
**Vide X 25 600 → 26 800 (1 200 uu).** Aucun mur, aucune rampe, aucun appui.

```
sans dash, à 1500 uu/s : 1500 × 0.765 × 0.70        =  803 uu  →  ÉCHEC (il en faut 1200)
avec dash, à 1500 uu/s : 803 + 900                  = 1703 uu  →  RÉUSSITE, marge 503 uu
```

**Il faudrait 2 250 uu/s pour le franchir au saut seul** — inatteignable pour qui n'a pas encore
appris l'air strafe. La leçon n'a qu'une solution, avec une marge d'un demi-module.
`Hazard_400` sur la lèvre d'appel, `Edge_800` des deux côtés. Fosse + rampe.

### T5 — ARÈNE (3200²) — 4 Grunts, virage à 90°
Reprise littérale du beat 4 de `§7` : *« 4 Grunts, arène 2400², un mur slammable visible mais non
nécessaire »* — portée à **3200²** pour loger le virage.
Entrée sur la face `−X`, sortie sur la face `+Y` → **virage à 90°**, que le slide rend gratuit
(`D26` : rotation du vecteur vitesse à 720 °/s, norme conservée).
2 × `Pillar_400` de couverture, 1 × `Wall_1600` slammable au fond (**visible, jamais nécessaire** —
le melee est introduit en L3, pas ici : table de progression `§7`).
**Aucune barrière** (arbitrage A). Le joueur peut traverser sans tirer ; demain le score le lui
facturera.

### T6 — RÉCAP (~12 800 uu, le long de +Y)
*« une brève application de tout ce qu'on a appris »*, dans l'ordre appris, sans temps mort :
décroché 400 → `Gate_Slide` → gap 600 → wall ride 1600 → gap 1200 au dash → 2 Grunts sur la ligne →
`BP_LevelEndTrigger`.

> ⚠️ **Écart assumé à la demande.** Louis a dit *« 30 secondes »*. À 2 000 uu/s, 30 s de course
> valent **60 000 uu**, soit **plus que tout le reste du tutoriel réuni**. Le récap est donc
> dimensionné à ~12 800 uu ; avec 5 obstacles et 2 ennemis il se joue en **~15–20 s**.
> Si Louis veut vraiment 30 s, il faut doubler l'emprise — à trancher.

---

## 4. Ce que ce plan ne contient volontairement pas

| Absent | Pourquoi |
|---|---|
| Barrière d'arène | `P3`, arbitrage A du 2026-08-24 |
| Verrou de mécaniques | Arbitrage B — la géométrie suffit |
| Checkpoint | Un tutoriel de ~60 s n'en a pas besoin (`§9.3` : 0–2 par niveau) |
| Raccourci Safe/Speed Way | `10_DoD §5` en exige un **par niveau** → ⚠️ **à trancher** : un tutoriel qui enseigne une seule voie contredit cette ligne. Proposition : le récap T6 porte l'unique bifurcation |
| Air strafe, melee, wall slam, verticalité | Introduits en L2/L3 selon la table de progression `§7` |
| `BP_Enemy_Tank` | L3 (`§7`), reporté au J18 |

---

## 5. Ordre de construction (après validation)

1. Renommer `L_W1_01_Ignition` → `L_W1_02_Redline` (⚠️ vérifier `DefaultMap` des réglages projet)
2. Renommer `Docs/Specs/BLOCKOUT_W1_01.md` → `BLOCKOUT_W1_02.md`, ce fichier → `BLOCKOUT_W1_01.md`
3. Générateur déterministe `Saved/j17_tutorial.py` (leçon `12_PIEGES §5.157` : sans générateur,
   aucune référence contre laquelle auditer)
4. Sondes de cote sur les 3 gaps + l'ouverture du `Gate_Slide` + la portée du mur de wall ride
5. Balayage de continuité du sol
6. **Arrêt. Playtest de Louis.** Un grief, un correctif, un test (leçon de l'itération 1 annulée).

---

## 6. CONSTRUIT — écarts au plan et mesures (2026-08-24)

Générateur : `Saved/j17_tutorial.py`. Sondes : `Saved/j17_verify.py`.
**178 acteurs** = 156 modules + 7 Grunts + 4 systèmes (`BP_LevelManager`, `BP_LevelEndTrigger`,
`BP_LightingRig`, `BP_Debug_LevelTimer`) + 7 moteur. 7 dossiers d'outliner.

### 6.1 Trois écarts au plan, tous imposés par une mesure

| Écart | Pourquoi |
|---|---|
| **T3 : deux murs opposés à 1000 uu**, au lieu d'un seul mur longeant le gap | `WallRide_DetectDistance` = **70 uu** (`07_TUNING §9`) — une trace latérale depuis la capsule. Un mur à 800 uu de l'axe du couloir n'aurait **jamais** été détecté : la section aurait été une fosse. 1000 uu est le seul écartement **validé au playtest** (J6, `§17`) |
| **Fosses de 400 → tranchées de 150 uu** | La reprise par escalier rebouchait 4 gaps sur 6 (`12_PIEGES §5.159`). Une tranchée sous `h_saut` (172) se ressaute sans aide : **plus rien n'est posé dans la trajectoire**. ⚠️ Compromis : en T3/T4 la tranchée se traverse à pied, donc les leçons sont **fortement suggérées, pas strictement forcées**. Cohérent avec `P3`. `DEPTH` est une constante du générateur |
| **T6 élargi à 2400** (X 28600..31000) | Le canal du `Gate_Slide` en occupe 1000 au centre ; il fallait 800 à l'est pour que le Speed Way ne traverse pas la pince. Les bouchons latéraux ne montent qu'à **350 uu au-dessus du sol** : ils barrent la course à `−400` (`h_saut` = 172) mais laissent passer la corniche à `Z = 0`. C'est ce qui fait de la bifurcation un vrai choix |

### 6.2 Ce qui a été mesuré

| Mesure | Résultat |
|---|---|
| Sondes de cote | **27/27** (9 écarts au 1ᵉʳ passage, tous corrigés) |
| Balayage X 0→28600, pas de 200 | **0 gap rebouché, 0 trou** |
| Balayage Y 4000→17400, pas de 200 | **0 gap rebouché, 0 trou** |
| Écartement wall ride T3 et T6 | **1000.0 exact** |
| Ouverture `Gate_Slide` | **Y 1200..2000, 140 uu de haut** |

> 📌 **Correction de doc** : `SPEC_LEVELDESIGN §3` annonce le `Gate_Slide` en « ouverture 800 L
> × **150** H ». La valeur réelle du mesh est **140**. Sans effet sur la jouabilité (un slide passe
> dans les deux cas), mais toute pièce calée sur 150 serait fausse de 10 uu.

### 6.3 Ce qui reste ouvert

- **Le premier Grunt (T0) est un pari.** Louis l'a jugé inutile dans l'ancien niveau ; je l'ai remis
  au motif qu'un couloir de 1600 n'est pas un départ large de 4800. À confirmer au playtest.
- **La durée (~50–65 s) est calculée, jamais chronométrée.**
- **Aucune mécanique n'a été jouée.** Que T4 exige le dash est une arithmétique. Que le joueur
  accroche le mur en T3 est le **vrai risque** et aucune mesure ne peut le trancher.
- **Aucun pixel vu** — ni lumière, ni lisibilité.
