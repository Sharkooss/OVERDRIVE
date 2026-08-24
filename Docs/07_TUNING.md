# 07 — TUNING (source de vérité des valeurs)

> **Aucune valeur de gameplay ne doit exister ailleurs que dans ce fichier.**
> Les Blueprints lisent ces valeurs via DataAssets ou variables `Instance Editable`.
>
> - `[À CALIBRER]` = valeur de départ, à valider en jeu. **Attendue à changer.**
> - `[VALIDÉ]` = testé en jeu et approuvé par Louis. Ne pas modifier sans son accord.
>
> Statut global au 2026-08-18 : **tout est `[À CALIBRER]`**, rien n'a encore été joué.

---

## 1. Unités & conversions

UE : `1 uu = 1 cm`. Toute vitesse interne est en **`uu/s`**.

| Représentation | Formule | Exemple |
|---|---|---|
| Interne (moteur) | `uu/s` | `3000` |
| HUD « SPEED » | `uu/s ÷ 10` | `300` |
| km/h réel | `uu/s × 0.036` | `108 km/h` |
| km/h « arcade » (optionnel, cosmétique) | `uu/s × 0.036 × 3` | `324 km/h` |

**Décision** : le HUD affiche par défaut `SPEED` (unité interne ÷ 10), conforme au GDD §6.
La key art montre des km/h — si Louis veut ce style, on utilise le facteur arcade ×3 **purement cosmétique**,
sans jamais toucher aux valeurs internes. Le choix se fait au moment du HUD (`Docs/Specs/SPEC_UI_HUD.md`).

### Échelle de référence (GDD §6 → uu/s)

| GDD | uu/s | HUD | Signification |
|---|---|---|---|
| 0 | 0 | 0 | immobile |
| 100 | 1000 | 100 | déplacement normal |
| 150 | 1500 | 150 | sprint |
| 200 | 2000 | 200 | très rapide |
| 300 | 3000 | 300 | excellent |
| 400 | 4000 | 400 | expert |
| 500+ | 5000+ | 500+ | vitesse extrême |

Repère externe : Titanfall 2 tourne autour de 1000–2500 uu/s. On vise **plus haut**, donc
la lisibilité du niveau est une contrainte de design forte (`Docs/Specs/SPEC_LEVELDESIGN.md`).

---

## 2. Personnage

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `CapsuleHalfHeight` | 88 | uu | À CALIBRER | standard UE |
| `CapsuleRadius` | 34 | uu | À CALIBRER | standard UE |
| `CapsuleHalfHeight_Slide` | 44 | uu | À CALIBRER | permet de passer sous les obstacles |
| `EyeHeight` | 64 | uu | À CALIBRER | offset caméra depuis le centre capsule |
| `MaxHealth` | 100 | pv | À CALIBRER | |
| `Gravity` | 2.4 | ×G | À CALIBRER | gravité arcade, chutes rapides et lisibles |
| `MaxStepHeight` | 50 | uu | À CALIBRER | franchissement généreux, ne casse pas le flow |
| `WalkableFloorAngle` | 50 | ° | À CALIBRER | |
| `GroundFriction` | 3.0 | — | À CALIBRER | descend à ~0.5 en slide |
| `BrakingDecelerationWalking` | 1500 | uu/s² | À CALIBRER | assez bas pour garder le momentum |

---

## 3. Vitesse & momentum

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `Speed_Walk` | 1000 | uu/s | À CALIBRER | vitesse de base |
| `Speed_SprintCap` | 1500 | uu/s | À CALIBRER | **plafond du sprint seul** |
| `Speed_HardCap` | 6000 | uu/s | À CALIBRER | plafond absolu, sécurité collision |
| `Accel_Ground` | 4000 | uu/s² | À CALIBRER | montée en vitesse progressive |
| `Accel_Air` | 4000 | uu/s² | À CALIBRER | `CMC.MaxAcceleration` en l'air. Avec `AirStrafe_AirControl`, donne l'accélération de contrôle aérien : `0.85 × 4000 = 3400 uu/s²`. **Ne pilote pas le gain de vitesse** (c'est `AirStrafe_SpeedGainPerSec`) |
| `MomentumDecayRate` | **800** | uu/s² | **RETUNÉ AU J7** (était 400) | perte au sol au-dessus du sprint cap. **Inopérante du J2 au J5** (`12_PIEGES §6.14`), réparée au J5. Repère : **1.9 s** pour ramener 3000 → 1500, soit ~4300 uu parcourus |
| `MomentumDecay_GraceTime` | **0.25** | s | **RETUNÉ AU J7** (était 0.35) | délai avant que la décroissance démarre. **Réarmée par `HandleLanded`, `EndDash` ET `EndWallRide`** |

> ### ⚠️ Le couple décroissance / grace est le chantier n°1 du J7
>
> **Constat de Louis au J6** : « c'est un peu trop simple d'accumuler de la vitesse sans la perdre ».
>
> `ApplyMomentumDecay` ne tourne **que si les 4 conditions sont réunies** :
> `bIsGrounded` **ET** état ∈ {`Idle`, `Walking`, `Sprinting`} **ET** `Grace ≤ 0` **ET** `vitesse > cap`.
> Donc **jamais en l'air, jamais en slide / dash / wall ride / saut / chute.** C'est voulu : la
> décroissance est le prix du *j'arrête d'enchaîner*, pas une punition d'erreur (`§10` s'en charge).
>
> **Le risque n'est pas le taux, c'est la grace.** `StartGrace(0.35 s)` est appelée par **trois**
> endroits — `HandleLanded`, `EndDash`, `EndWallRide`. Au J7 le bunny hop fait atterrir toutes les
> ~0.6 s : **chaque atterrissage réarme 0.35 s de grace**, donc la décroissance ne tourne qu'une
> fraction du temps, et pendant une chaîne wall ride → wall jump → atterrissage → dash elle peut
> **ne jamais tourner**. C'est la famille exacte de **D41** (fenêtre de slide réarmée par le dash),
> qui avait coûté un playtest à accuser le dash à tort.
>
> **Mesurer avant de tuner.** L'overlay `F3` affiche depuis le J6 une ligne `DECAY` (`OD_9_Decay`)
> qui donne `active`, **laquelle des 4 conditions bloque** (`atcap` / `air` / `state` / `grace`),
> l'excès au-dessus du cap, et le **temps cumulé passé au-dessus du cap**. Le chiffre à regarder est
> le **ratio de temps où `active = true`** pendant une chaîne. S'il est proche de zéro, c'est
> `MomentumDecay_GraceTime` qu'il faut baisser, **pas** `MomentumDecayRate` qu'il faut monter.
>
> Ordres de grandeur, sortie de wall ride à 2500 uu/s (retour au sprint cap 1500) :
>
> | `MomentumDecayRate` | temps pour retomber au cap | + grace | distance parcourue |
> |---|---|---|---|
> | **400** (actuel) | 2.5 s | ~2.85 s | ~5700 uu |
> | 600 | 1.7 s | ~2.0 s | ~4000 uu |
> | 800 | 1.25 s | ~1.6 s | ~3200 uu |
>
> Après une grosse chaîne à 4000 uu/s, l'actuel donne **6.25 s** au-dessus du cap, soit la quasi-
> totalité d'un niveau court. **Hypothèse de départ à tester, pas à croire : 600–800.**
>
> #### État au J7 (2026-08-19) — **les deux valeurs sont toujours à 400 et 0.35, volontairement**
>
> Le J7 a livré les deux prérequis de la mesure et **n'a touché à aucune des deux clés** :
> - **l'instrument** — ligne `DECAY` de l'overlay `F3` (posée au J6) ;
> - **le terrain** — la **zone K** du sandbox (`SPEC_MOVEMENT §13.2`), qui est le premier endroit du
>   projet où une chaîne complète est possible.
>
> **Le ratio ne se mesure pas sans jouer** (`CLAUDE.md` R8) : aucun outil ne sait enchaîner
> rampe → slide → gap → wall ride → wall jump → hops. La mesure est donc **à faire par Louis**,
> et le retune se décide après. Tuner à l'aveugle ici produirait exactement les deux valeurs
> fausses qui s'annulent contre lesquelles ce bloc met en garde.
>
> ### ✅ Retune fait — **`800` / `0.25`**, décidé par Louis le 2026-08-19 (fin de J7)
>
> Le bunny hop ayant été coupé le même soir (**D52**, §6), le risque annoncé plus haut — une grace
> réarmée toutes les 0.77 s qui aurait faussé la mesure — **n'existe plus**. Les réarmeurs
> redeviennent les trois d'origine : `HandleLanded`, `EndDash`, `EndWallRide`.
>
> Louis a tranché sur le **haut** de la fourchette proposée (600–800) et a resserré la grace :
> le taux **double** et le délai passe sous le quart de seconde. Effet combiné, sortie de wall ride
> à 2500 uu/s :
>
> | | avant (400 / 0.35) | **après (800 / 0.25)** |
> |---|---|---|
> | temps pour retomber au cap | 2.5 s + grace = **2.85 s** | 1.25 s + grace = **1.50 s** |
> | distance parcourue au-dessus du cap | ~5700 uu | **~3000 uu** |
>
> **La vitesse excédentaire ne dure plus qu'un tiers de ce qu'elle durait.** C'est ce que visait le
> constat du J6 — « c'est un peu trop simple d'accumuler de la vitesse sans la perdre ».
>
> ⚠️ **Statut : à confirmer manche en main.** Vérifié en PIE que le composant lit bien `800` / `0.25`
> au `BeginPlay`, mais la sensation n'a pas encore été jugée. Le signal le plus lisible est le
> **gap de 1200 uu de la zone K** (`SPEC_MOVEMENT §13.2`) : on sort de la rampe à ~2100 uu/s et on a
> 2716 uu de deck avant de sauter. À 800 uu/s², ces 2716 uu coûtent maintenant assez de vitesse pour
> que le saut devienne serré — **si le gap n'est plus franchissable sans dash, c'est trop fort.**
| `SpeedRetention_Landing` | 0.92 | ratio | À CALIBRER | vitesse conservée à l'atterrissage |
| `SpeedRetention_Jump` | 1.0 | ratio | À CALIBRER | saut = pas de perte horizontale |
| `Speed_IdleThreshold` | 50 | uu/s | À CALIBRER | en dessous et sans input → état `Idle` |
| `Input_MoveDeadZone` | 0.05 | ratio | À CALIBRER | norme mini de `IA_Move` pour compter comme un input (air strafe §7, dash §8) |

**Principe** : le sprint plafonne à `Speed_SprintCap`. Au-delà, la vitesse ne s'obtient
que par slide-boost, dash, wall ride et bunny hop, et **décroît** si le joueur ne fait plus rien.

---

## 4. Sprint

| Clé | Valeur | Unité | Statut |
|---|---|---|---|
| `Sprint_TimeToMax` | 0.6 | s | À CALIBRER |
| `Sprint_RequiresForwardInput` | true | bool | À CALIBRER |
| `Sprint_Mode` | **Hold to WALK** | — | À CALIBRER (option dans Settings) |

> **On court par défaut (J4, `D25`).** La course est l'essence du jeu : elle ne se mérite pas,
> elle se subit. `Speed_SprintCap` (1500) est la vitesse **par défaut** ; `Shift` **maintenu** fait
> retomber à `Speed_Walk` (1000).
>
> L'inversion est faite dans `BP_PlayerCharacter.SetWalkInput` — `SetSprintHeld(NOT bHeld)` —
> et **pas** dans `BPC_MovementState`, dont la sémantique interne (`bSprintHeld` = « le joueur veut
> courir ») reste correcte. `BeginPlay` appelle `SetWalkInput(false)` une fois, sinon on marcherait
> jusqu'au premier appui sur `Shift`.
>
> L'asset s'appelait `IA_Sprint` ; **renommé en `IA_Walk` au J4** (2026-08-19), avec la fonction
> `SetSprintInput` → **`SetWalkInput`**. Plus aucun nom ne ment sur ce qu'il fait.

---

## 5. Slide

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `Slide_MinEntrySpeed` | 900 | uu/s | ⛔ **INACTIVE** | supprimée du code au J4 (`D30`) : maintenir `Ctrl` au sol déclenche **toujours** un slide, quelle que soit la vitesse |
| `Slide_EntryBoost` | **0** | uu/s | À CALIBRER | **passé de 400 à 0 au J4** — le slide ne crée plus de vitesse sur le plat (`D24`). Reste un bouton si un petit coup de pouce s'avère nécessaire |
| `Slide_HoldTime` | 1.0 | s | À CALIBRER | **durée pendant laquelle la vitesse est strictement conservée**, décroissance zéro. Se **réarme** dès qu'une pente fait ré-accélérer |
| `Slide_SlopeMinSin` | 0.1 | sin(θ) | À CALIBRER | pente minimale (≈ 5.7°) pour qu'un slide démarre **sans condition de vitesse** |
| `Slide_TurnRate` | 720 | °/s | À CALIBRER | **vitesse de virage du slide** : la vélocité pivote vers le **cap** (`SlideHeadingDir`) à cette cadence. 720 = un **demi-tour en 0.25 s**. C'est *le* curseur de la mécanique |
| `Slide_HeadingFollowSpeed` | **2.5** | /s | **[À CALIBRER]** | vitesse du filtre passe-bas du **cap** de slide (option D, J8bis — `D53`). Plus haut = le slide colle au regard (retour au comportement `D26` pur, viser en slidant refait tourner) ; plus bas = slide plus « lourd », visée plus libre, virages voulus plus lents. `VInterpTo` sur un **vecteur**, jamais sur un yaw |
| `Slide_MaxDuration` | 3.0 | s | ⛔ **INACTIVE** | ne met plus fin au slide (`D30`). Le compteur tourne encore et s'affiche dans l'overlay (`decay x / 3.00`), **à titre indicatif seulement** |
| `Slide_Friction` | **0.15** | —/s | À CALIBRER | coefficient de décroissance exponentielle, **appliqué seulement après `Slide_HoldTime`**. **Passé de 0.4 à 0.15 au J4** : ça tombait trop vite, un long tunnel devenait infranchissable |
| `Slide_ExitSpeedMin` | 1200 | uu/s | ⛔ **INACTIVE** | supprimée du code au J4 (`D30`) : on peut rester en slide **jusqu'à 0 uu/s** tant que la touche est tenue |
| `Slide_SlopeAccelBonus` | 1800 | uu/s² | À CALIBRER | accélération **vectorielle vers l'aval**, multipliée par `sin(pente)` : 466 / 900 / 1273 uu/s² à 15° / 30° / 45°. Repère : la gravité réelle donnerait `2.4 g × sin θ` = 1176 uu/s² à 30°. **Depuis le J17 elle est amortie** par `Slide_SlopeSpeedTarget` ci-dessous |
| `Slide_SlopeSpeedTarget` | **3500** | uu/s | **⚠️ À CALIBRER (J17)** | **plafond asymptotique de la vitesse gagnée en pente.** Clé neuve du 2026-08-24, sur retour de Louis : *« si une slope est trop longue la speed qu'on gagne est bcp trop forte, j'atteins 5000+ juste en glissant […] au-delà de 3500 ça fait tendu »*. ⚠️ **Elle ne vit PAS dans `DA_Movement_Default`** — voir l'encadré ci-dessous |

> ### L'amortissement de pente — exponentielle inversée (J17)
> `BPC_Slide.SlideStep` et `CrouchStep` multiplient l'accélération de pente par un facteur qui
> s'annule quand la vitesse atteint la cible :
> ```
> accel_effective = Slide_SlopeAccelBonus × dt × MapRangeClamped(v, 0..Target, 1..0)
>                 = Slide_SlopeAccelBonus × dt × clamp(1 − v / Target, 0, 1)
> ```
> Soit `dv/dt = a·sinθ·(1 − v/T)`, dont la solution est `v(t) = T − (T − v₀)·e^(−t/τ)` avec
> `τ = T / (a·sinθ)`. **La vitesse tend vers `T` sans jamais la dépasser, quelle que soit la
> longueur ou l'inclinaison de la pente.**
>
> | Sur une pente à 30°, depuis 2000 uu/s | 2 s | 4 s | 8 s | ∞ |
> |---|---|---|---|---|
> | avant le J17 (accélération constante) | 3800 | 5600 | **plafonnée par `Speed_HardCap` = 6000** | 6000 |
> | après (τ = 3.9 s) | 2600 | 2960 | 3300 | **3500** |
>
> **Ce qui n'a PAS été touché** : `Slide_Friction`, `Slide_HoldTime` et son réarmement (`D24`/`D27`),
> le virage angulaire (`D26`), le cap lissé (`D53`), le plancher `bForcedSlide`. En dessous de la
> cible le slide se comporte **exactement** comme validé au J4.
>
> ⚠️ **Entrer en slide au-dessus de 3500** (après un wall ride, un dash) : le facteur vaut 0, la pente
> n'ajoute plus rien — mais elle **ne freine pas** non plus. Seule la friction fait redescendre.
> Cette clé plafonne la vitesse **produite par les pentes**, pas la vitesse du joueur.
>
> 📌 **Écart à R3 assumé et mesuré.** La clé est une variable `Instance Editable` de **`BPC_Slide`**
> (catégorie `Slide`, défaut **3500**), pas une entrée de `PDA_MovementData`. Raison : une variable
> ajoutée à `PDA_MovementData` par outil n'est **pas exposée en lecture depuis un autre Blueprint**
> — `create_node` refuse le getter (`12_PIEGES §5.161`). R3 autorise explicitement les deux formes
> (*« DataAssets / variables `Instance Editable` + `Category` »*). **À rapatrier dans le DataAsset le
> jour où Louis ajoutera la clé à la main**, comme pour les enums et les structs.
> ⚠️ Une clé morte `Slide_SlopeSpeedTarget` avait été créée dans `PDA_MovementData` puis **retirée** :
> une clé que personne ne lit est exactement le piège `D40`.
| `Slide_Cooldown` | 0.25 | s | ⛔ **INACTIVE** | l'anti-spam protégeait le boost d'entrée, qui vaut désormais 0. Un cooldown créerait un état « je tiens `Ctrl` et je ne slide pas » — interdit (`D30`) |
| `Slide_JumpWindow` | 0.20 | s | ⛔ **jamais implémentée** | le saut conserve déjà 100 % du momentum (`SpeedRetention_Jump = 1.0`), la fenêtre n'a pas d'objet en l'état |
| `Slide_CameraDrop` | 40 | uu | À CALIBRER | descente caméra — **pas de code au J4** : le crouch du CMC fait déjà descendre la caméra de 44 uu (`D21`) |
| `Slide_CameraTilt` | 6 | ° | À CALIBRER | **reporté au J14** (juice) |

> ### Le modèle de slide (refondu au J4 après playtest — `D24`)
>
> **Le slide ne crée jamais de vitesse sur le plat. Il la préserve.** C'est un outil de *virage*,
> pas un accélérateur. Le premier prototype donnait +400 uu/s gratuits à chaque appui : trop fort,
> aucune difficulté mécanique. Refondu.
>
> **Trois phases, par frame :**
>
> 1. **Pente** — accélération **vectorielle vers l'aval** :
>    `Velocity.XY += (FloorNormal.X, FloorNormal.Y) × Slide_SlopeAccelBonus × dt`.
>    Les composantes horizontales de la normale pointent déjà vers l'aval et ont pour norme `sin(θ)` :
>    la mise à l'échelle par l'inclinaison est **gratuite et exacte**. Comme c'est vectoriel et non
>    scalaire, ça fonctionne **à l'arrêt** — on se laisse glisser sans toucher à l'avant.
>    En montée, le même vecteur freine. Aucun cas particulier.
> 2. **Conservation** — tant que `Slide_HoldTime` n'est pas épuisée, la vitesse est **strictement
>    conservée**, décroissance nulle. C'est la fenêtre où l'on tourne à 180° sans rien perdre.
> 3. **Décroissance** — ensuite seulement : `Speed -= Slide_Friction × Speed × dt`.
>
> **Le compteur se réarme dès que la pente fait ré-accélérer** (`newSpeed > oldSpeed`). Rejoindre une
> descente en plein slide relance donc 1 s de conservation derrière. `Slide_MaxDuration` ne compte
> que le temps de décroissance : une pente ne consomme pas ce budget.
>
> **Le virage est piloté angulairement, pas par l'accélération du CMC** (`D26`). Compter sur
> `MaxAcceleration` pour tourner était l'erreur : à 2500 uu/s, inverser sa course demande 5000 uu/s
> de changement, soit **1.25 s** à 4000 uu/s² — d'où la sensation de « glisser sur le sol sans
> pouvoir tourner ». Désormais `BPC_Slide` fait **pivoter le vecteur vitesse vers le regard** à
> `Slide_TurnRate` °/s, norme conservée. `720 °/s` = demi-tour en **0.25 s**, ça accroche.
>
> **On ne peut pas accélérer accroupi.** `BPC_Slide` écrit `CMC.MaxWalkSpeedCrouched = vitesse
> courante` à chaque frame : à 0 uu/s on ne bouge pas, même en poussant l'avant. Cette clé prime
> sur `MaxWalkSpeed` dès que le personnage est accroupi (cf. `12_PIEGES_OUTILLAGE §6.6`).
>
> **Exception obligatoire — le dé-crouch bloqué** (`D27`). Accroupi **sous un plafond bas**, ce
> plafond de 0 uu/s est un **softlock** : on ne peut plus ni se lever ni bouger. Quand
> `bForcedSlide` est vrai, le plancher passe donc à **`Speed_Walk`** : on rampe pour sortir, et
> comme 1000 > `Slide_MinEntrySpeed` (900), un nouvel appui sur `Ctrl` relance un slide.
>
> **Chiffres du modèle** (entrée à 1500 uu/s sur du plat) : 1 s à vitesse constante, puis
> décroissance à 0.15 → `Slide_ExitSpeedMin` (1200) atteint après **1.5 s**, soit **~3500 uu**
> parcourus. Entrée à 2500 (après un air strafe) : `Slide_MaxDuration` (3 s) devient le
> déclencheur, pour **~8000 uu**. Le tunnel de la zone B fait 4000 uu.
>
> Pendant le slide, `CMC.GroundFriction` et `BrakingDecelerationWalking` sont mis à **0** : toute la
> dynamique est pilotée par `BPC_Slide`, sans double comptage.
>
> ### `D30` — maintenir la touche **est** l'état slide
>
> Règle unique, sans exception : **au sol, `IA_Slide` tenu ⇒ on est en `Sliding`.**
> Il ne doit exister **aucun** instant où le joueur tient la touche et n'est pas en slide.
> Toutes les gardes de sortie et d'entrée qui pouvaient créer cet écart ont été supprimées —
> d'où les 4 clés `INACTIVE` ci-dessus.
>
> - **Entrée** : aucune condition de vitesse, de pente ni de cooldown. Retentée **chaque frame**
>   tant que la touche est tenue, donc l'atterrissage touche-tenue déclenche le slide au contact,
>   sans fenêtre de buffer à respecter.
> - **Sortie** : **relâche de la touche** ou **perte du sol**. Rien d'autre.
> - On peut donc rester accroupi-slide **jusqu'à 0 uu/s**. C'est voulu : la vitesse se gère par
>   la décroissance, pas par un seuil qui éjecte le joueur de l'état.
>
> **Direction** : la cible du virage est `regard + strafe`, pas le regard seul —
> `ActorForward × Move.Y + ActorRight × Move.X`, et le regard seul si l'input est nul.
> `Q`/`D` infléchissent donc la trajectoire en plus de la souris (`D31`).
>
> ### `D53` — le slide suit un **cap lissé**, pas le regard instantané (J8bis)
>
> Depuis que le laser existe, **viser à la souris pendant un slide faisait tourner le joueur** :
> le vecteur vitesse pivotait vers le regard *instantané* à `Slide_TurnRate`.
>
> Le slide suit désormais `SlideHeadingDir`, un **filtre passe-bas vectoriel** sur la cible de `D31` :
>
> ```
> SlideHeadingDir = normalize( VInterpTo( SlideHeadingDir, normalize(aimXY), dt, Slide_HeadingFollowSpeed ) )
> ```
>
> - **Entrée en slide** : `SlideHeadingDir` = direction horizontale normalisée de `CMC.Velocity`
>   (repli sur le forward du regard si la vitesse horizontale est nulle) — le slide part *là où on va*.
> - Un **coup d'œil bref** pour viser puis retour = excursion qui s'annule, le cap ne bouge presque pas.
> - Un **virage voulu** (direction tenue) = le cap converge et le slide tourne comme avant, à `Slide_TurnRate`.
> - **Pas de zone morte, pas de seuil, pas de mode caché.** Lissage continu.
> - `Slide_TurnRate`, la norme de la vitesse et tout le reste de `D26` sont **inchangés**.
>
> ⚠️ Le lissage est **vectoriel**. Un filtre sur un yaw flottant casserait au passage ±180° :
> viser derrière soi ferait faire un tour complet au joueur. Ne jamais réécrire ça en angles.
>
> La table d'états autorise `Idle → Sliding` et `Walking → Sliding` (`D23`) : le slide ne dépend
> ni du sprint, ni de la vitesse.

---

## 6. Saut & bunny hop

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `Jump_ZVelocity` | 900 | uu/s | À CALIBRER | |
| `Jump_MaxCount` | 1 | — | À CALIBRER | pas de double jump (le dash le remplace) |
| `Jump_CoyoteTime` | 0.12 | s | À CALIBRER | |
| `Jump_BufferTime` | 0.15 | s | À CALIBRER | saut anticipé avant l'atterrissage |
| `BHop_PerfectWindow` | 0.10 | s | ⛔ **COUPÉ — D52** | |
| `BHop_SpeedGain` | 120 | uu/s | ⛔ **COUPÉ — D52** | |
| `BHop_MaxChainGain` | 1500 | uu/s | ⛔ **COUPÉ — D52** | |
| `BHop_FrictionSkip` | true | bool | ⛔ **COUPÉ — D52** | |

> ### ⛔ D52 — le bunny hop est coupé du scope (playtest J7, 2026-08-19)
>
> **Verdict de Louis, manche en main** : « le bunny hop rajoute trop de vitesse, je n'aime pas ;
> juste avant c'était vraiment bien ». **Le gain de vitesse reste l'affaire du seul air strafe.**
>
> Implémenté le 2026-08-19, **supprimé le même jour** après essai. `BPC_MovementState` est revenu
> exactement à son état du J6 : 15 nœuds dans `DoJump`, 37 dans le Tick, 33 fonctions,
> 61 variables — vérifié compteur par compteur.
>
> **Les 4 clés restent dans ce tableau, avec leurs valeurs**, pour que la décision soit lisible et
> réversible. Elles ne sont lues par aucun code. Le DataAsset `PDA_MovementData` les expose toujours.
>
> C'est la boucle `10_DEFINITION_OF_DONE §2` appliquée telle quelle : *prototype → test → pas fun →
> **supprimer***. La feature était fonctionnelle et mesurée (2000 → 2120 uu/s) ; ce n'est pas un bug
> qui l'a tuée, c'est le game feel. Une deuxième source de vitesse par-dessus l'air strafe rendait
> l'accumulation trop facile — même famille de constat que **D24** sur le slide (« trop grand boost
> sans aucun effort »).
>
> **Ne pas la réimplémenter sans un arbitrage explicite de Louis.** Si elle revient un jour, le
> chemin est documenté dans `Docs/Journal/2026-08-19_J7_BunnyHop.md`.

---

## 7. Air strafe

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `AirStrafe_AirControl` | 0.85 | ratio | À CALIBRER | passé de 0.55 au J3 : contrôle aérien jugé inexistant au playtest |
| `AirStrafe_MaxAccel` | 4000 | uu/s² | À CALIBRER | clamp #1 du modèle. Doit rester **au-dessus** de `SpeedGainPerSec`, sinon c'est lui qui borne le gain |
| `AirStrafe_GainAngleMax` | 60 | ° | À CALIBRER | angle max input/vélocité donnant du gain |
| `AirStrafe_SpeedGainPerSec` | 1200 | uu/s² | À CALIBRER | clamp #2, **c'est lui qui borne le gain en pratique** |
| `AirStrafe_NoGainAboveSpeed` | 5000 | uu/s | À CALIBRER | plafond du gain aérien |
| `AirStrafe_WishSpeedCap` | 1500 | uu/s | **VALIDÉ 2026-08-19** | **la clé du modèle.** Doit valoir `Speed_SprintCap` → modèle **Quake 3** : le strafe fonctionne en diagonale (`Z+Q` / `Z+D` + souris). Une valeur basse donne le modèle Quake 1/CPMA, où il faut lâcher `Z` |

**Modèle retenu** : accélération vectorielle style Quake/Source (projection de la vélocité sur
la direction d'input, gain si l'angle est dans `GainAngleMax`). C'est ce qui rend le bunny hop
et le strafe *apprenables* plutôt qu'aléatoires.

> **Quel modèle d'air strafe ? (tranché au J3, validé en playtest)**
> Il en existe deux, et ils **ne se jouent pas pareil** :
>
> | Modèle | `WishSpeedCap` | Comment on strafe |
> |---|---|---|
> | Quake 1 / CPMA | ~30 (bridé, bas) | touche latérale **seule** — il faut lâcher `Z` |
> | **Quake 3 ← retenu** | = vitesse de course | **`Z+Q` / `Z+D` + souris**, la diagonale naturelle |
>
> La garde du gain est `AddSpeed = WishSpeedCap − Dot(vitesse, direction_input)`. En diagonale
> l'input est à 45° de la vitesse, donc à 1500 uu/s la projection vaut `1500 × cos(45°) ≈ 1060` :
> avec un `WishSpeedCap` bas, `AddSpeed` est négatif et **aucun gain n'est possible**.
> C'est le modèle Quake 3 qu'attend un joueur de FPS arcade — validé manche en main.
>
> **Plafond atteignable = `WishSpeedCap / cos(angle)`** : 2121 uu/s en diagonale à 45°,
> davantage à mesure qu'on élargit l'angle à la souris. C'est là qu'est le skill.
>
> **`AirStrafe_WishSpeedCap` suit `Speed_SprintCap`.** Si le sprint cap bouge, cette clé bouge avec.
> Idem pour `_SpeedGainPerSec`, calé sur `sv_airaccelerate × wishspeed` de Quake rééchelonné
> (`300 u/s² × 1500/320 ≈ 1400`, arrondi prudent à 1200).

---

## 8. Dash

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `Dash_Distance` | 900 | uu | À CALIBRER | |
| `Dash_Duration` | 0.16 | s | À CALIBRER | court et sec |
| `Dash_Cooldown` | 1.4 | s | À CALIBRER | |
| `Dash_MaxCharges` | 1 | — | À CALIBRER | upgrade peut monter à 2 |
| `Dash_RequiresSurfaceTouch` | true | bool | **À CALIBRER (J8quinquies)** | **le cooldown ne suffit plus : il faut AUSSI avoir touché une surface (sol ou accroche wall ride) depuis le dernier dash** (**D57**). `false` restaure à l'identique le comportement d'avant : un dash disponible dès que `Dash_Cooldown` est écoulé, y compris en plein vol |
| `Dash_SpeedRetention` | 1.0 | ratio | À CALIBRER | **conserve la vitesse horizontale (GDD §13)** |
| `Dash_MinExitSpeed` | 1400 | uu/s | À CALIBRER | plancher de sortie |
| `Dash_GravityScale` | 0.0 | ×G | **INACTIVE** | l'apesanteur est obtenue en réécrivant `Velocity` chaque frame, pas via `GravityScale` (**D31**) |
| `Dash_ZLockOnGround` | true | bool | **INACTIVE** | le dash suit le regard, pitch compris, au sol comme en l'air (**D37**, playtest J5) |
| `Dash_FOVKick` | +12 | ° | À CALIBRER | |
| `Dash_FOVReturnSpeed` | 8.0 | — | À CALIBRER | vitesse du `FInterpTo` qui ramène le FOV (≈ 0.3 s). Ajoutée au J5 |
| `Dash_IFrames` | 0.0 | s | À CALIBRER | **par défaut : pas d'invincibilité** |

**Valeur dérivée** (calculée au `BeginPlay`, pas une clé) :
`DashSpeed = Dash_Distance / Dash_Duration` = **5625 uu/s**. C'est la vitesse *pendant* les 0.16 s,
pas la vitesse de sortie.

**Décision** : le dash **ne donne pas** de gros boost de vitesse (GDD §13). Il sert à réorienter,
franchir, atteindre un mur. Si en playtest il paraît mou, augmenter `Dash_Distance` avant `SpeedRetention`.

> **D30 — la vitesse de sortie n'est pas la vitesse de dash.** À la sortie, la norme repart à
> `max(VitesseEntrée × Dash_SpeedRetention, Dash_MinExitSpeed)` — **pas** à 5625.
> Le dash est donc une **réorientation à norme conservée** : on garde sa vitesse, on change sa
> direction à 360°. Sans ça, `TargetSpeed = max(EntrySpeed, DashSpeed)` de `SPEC_MOVEMENT §8 [3]`
> offrirait 5625 uu/s gratuits à chaque appui et le dash deviendrait *la* mécanique de vitesse,
> ce que le GDD §13 interdit explicitement.

> **D38 — la vitesse d'entrée se lit sur la vélocité réelle du CMC, pas sur `HorizontalSpeed`.**
> `BPC_MovementState.HorizontalSpeed` est calculée au tick de `BPC_MovementState`, qui s'exécute
> **avant** `BPC_Dash` (D32) : au moment où `StartDash` la lisait, elle avait **une frame de retard**.
> En enchaînant slide et dash, la valeur mémorisée pouvait donc être celle du dash précédent —
> et le joueur ressortait à 5625 uu/s au lieu de sa vraie vitesse, en boucle.
> `StartDash` lit désormais `CMC.Velocity` directement. **Signalé par Louis au playtest J5** :
> « en slidant et dashant tout le temps je suis constamment à 5625 uu/s ».

> **D57 — un dash par contact de surface.** Le cooldown seul autorisait à enchaîner les dashs
> pendant un saut long : « là on peut limite voler en spammant les dash » (Louis, J8quinquies).
> La charge est désormais rendue quand **les deux** conditions sont vraies :
> `Dash_Cooldown` écoulé **ET** `bSurfaceTouchedSinceDash == true`. Le drapeau tombe à `false`
> dans `StartDash` (le dash **consomme** le contact) et repasse à `true` uniquement quand
> `CMC.IsMovingOnGround()` est vrai hors dash, ou sur le dispatcher `OnWallRideStarted`.
> ⚠ **`Dash_Cooldown` et `Dash_MaxCharges` sont inchangés** : la nouvelle règle est une **garde
> d'entrée**, pas une modification du cycle de charge. Conséquence à connaître pour lire l'overlay :
> en l'air, `DASH charges` peut afficher `1/1` alors que le dash est refusé — c'est le drapeau qui
> bloque, pas la charge.

---

## 9. Wall ride

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `WallRide_MinEntrySpeed` | 1200 | uu/s | À CALIBRER | |
| `WallRide_MaxDuration` | **0** | s | **INACTIVE — VALIDÉ 2026-08-19** | **Playtest J6** : accroche **illimitée** (**D47**). `0` = pas de sortie par durée. Une valeur > 0 la réactive |
| `WallRide_MaxWallAngle` | 20 | ° | À CALIBRER | écart max à la verticale |
| `WallRide_DetectDistance` | 70 | uu | À CALIBRER | trace latérale depuis la capsule |
| `WallRide_GravityScale` | **0** | ×G | **INACTIVE — VALIDÉ 2026-08-19** | **Playtest J6** : plus de glisse vers le bas, **l'altitude est verrouillée** pendant le ride (**D47**) |
| `WallRide_SpeedRetention` | **1.0** | ratio/s | **VALIDÉ 2026-08-19** | **Playtest J6** : la vitesse est conservée **exactement**, ni gain ni perte (**D47**) |
| `WallRide_UpwardBoost` | **0** | uu/s | **INACTIVE — VALIDÉ 2026-08-19** | **Playtest J6** : on s'accroche **à l'horizontale**, sans pop vertical (**D47**) |
| `WallJump_ZVelocity` | **1200** | uu/s | **VALIDÉ 2026-08-19** | **Playtest J6** : 800 était **sous** `Jump_ZVelocity` (900) — le wall jump sautait moins haut qu'un saut normal (**D48**) |
| `WallJump_AwayVelocity` | **700** | uu/s | **⚠️ À CALIBRER (J17)** | poussée perpendiculaire au mur (**D48**). **`1000 → 700` le 2026-08-24, 2ᵉ passe** : à 100 de boost Louis sortait encore à **3200 uu/s**, parce que c'est cette clé — pas le boost — qui domine le gain (quadrature, encadré ci-dessous). ⚠️ **Elle pilote aussi la portée latérale** : `Away × t_air_wj (1.02 s)`, soit **714 uu contre 1020**. Un couloir de wall ride de **1000 uu ne se traverse plus en un saut** — l'écartement de référence de `§17` est à revoir avec le level design |
| `WallJump_ForwardBoost` | **0** | uu/s | **INACTIVE (J17)** | gain dans l'axe du regard. `300 → 100 → **0**` le 2026-08-24 : *« le boost de vitesse est un peu trop abusé »*, puis *« il faudrait vraiment réduire la poussée latérale aussi ainsi que la poussée forward, c'est trop broken »*. Une valeur > 0 le réactive |
| `WallRide_SameWallCooldown` | **0.3** | s | **⚠️ À CALIBRER (J17)** | empêche de camper un seul mur. **`0.6 → 0.3` le 2026-08-24**, demandé par Louis : *« on se sent bloqué, c'est pas ce que je veux »* |
| `WallRide_CameraTilt` | 12 | ° | **VALIDÉ 2026-08-19** | roulis **vers l'extérieur** — câblé au J6 (**D49**). Signe : `Roll = −WallSide × CameraTilt`. Une valeur **négative** inverse le sens |
<!-- ENCADRÉ QUADRATURE — J17 -->

> ### ⚠️ Le wall jump ne conserve PAS la norme — `D48` dit l'inverse du code (lu au J17)
> `BPC_WallRide.TryWallJump` calcule :
> ```
> V_xy = normalize(regard aplati ⊥ mur) × (RideSpeed + WallJump_ForwardBoost)
>      + WallNormal × WallJump_AwayVelocity
> ```
> Le regard est **projeté hors de la normale** avant normalisation : les deux termes sont donc
> **orthogonaux**, et les normes s'ajoutent **en quadrature**.
> ```
> V_sortie = sqrt( (RideSpeed + ForwardBoost)² + AwayVelocity² )
> ```
> **Conséquence : même avec `ForwardBoost = 0`, une chaîne de murs accélère** — la poussée latérale
> de 1000 uu/s gonfle la norme à chaque saut.
>
> Chaîne de 4 sauts depuis **2300 uu/s** (vitesse réelle en jeu, `overdrive-vitesse-reelle-en-jeu`) :
>
> | | saut 1 | saut 2 | saut 3 | saut 4 | gain |
> |---|---|---|---|---|---|
> | `Fwd 300 / Away 1000` — avant le J17 | 2600 | 2879 | 3143 | **3393** | +1093 |
> | `Fwd 100 / Away 1000` — 1ʳᵉ passe | 2508 | 2700 | 2879 | **3048** | +748 |
> | **`Fwd 0 / Away 700`** — aujourd'hui | 2404 | 2504 | 2600 | **2693** | **+393** |
> | `Fwd 0 / Away 500` | 2354 | 2406 | 2458 | **2508** | +208 |
>
> **La clé dominante est `AwayVelocity`, pas le boost** : à `Fwd 0 / Away 1000` la chaîne gagne
> encore +748. C'est ce qui a fait échouer la 1ʳᵉ passe (Louis sortait toujours à 3200).
>
> ### ⚠️ Effet de bord mesuré : `AwayVelocity` pilote aussi la portée latérale
> `portée = AwayVelocity × t_air_wj (1.02 s)` → **1020 uu à 1000, 714 uu à 700.**
> `07_TUNING §17` donne **1000 uu** comme écartement de référence des couloirs de wall ride, calé
> justement sur `Away = 1000` (cf. `Docs/Journal/2026-08-24_J15_Blockout_W1_01.md §3`).
> **À 700, un couloir de 1000 ne se traverse plus en un saut.** À rejuger avec le level design.
>
> 📌 **Le correctif propre reste une correction de graphe, pas une valeur** : renormaliser le vecteur
> à `RideSpeed + ForwardBoost` après l'addition. Mesuré : à 2300 uu/s cela donne une sortie à
> **2300 exactement** (gain nul, quel que soit le nombre de sauts) tout en conservant **92 %** de la
> poussée latérale (917 uu au lieu de 1000) — **strictement mieux que baisser `AwayVelocity`**, qui
> perd 29 % de portée *et* laisse un gain de +393. C'est ce que `SPEC_MOVEMENT` décrit déjà sous
> `D48` (« norme conservée, direction libre ») et que le code ne fait pas. **Non fait au J17** :
> c'est une modification de code validé au J6, elle attend l'accord de Louis.
| `WallRide_CameraTiltSpeed` | 10 | /s | **VALIDÉ 2026-08-19** | **J6** — vitesse du `FInterpTo` du roulis, aller **et** retour |
| `WallRide_TraceInterval` | 0.03 | s | À CALIBRER | fréquence des traces de détection (~33 Hz), **accumulateur dans le Tick** et non timer (**D43**) |
| `WallRide_DetachDotThreshold` | **0.5** | — | **⚠️ À CALIBRER (J8quater)** | `Dot(WishDir_repère_mur, Normal)` au-delà duquel l'input compte comme « je pousse loin du mur ». **Était `0.7` (VALIDÉ J6), passée à `0.5` au J8quater** : `Z+D` en diagonale exacte vaut `cos(45°) = 0.7071`, soit **1 % de marge** au-dessus de l'ancien seuil — Louis demande que `Z+D` décroche de façon fiable. `0.5` = **60° de tolérance**. Revenir à `0.7` est un changement d'une valeur (**D55**) |
| `WallRide_DetachLookAngle` | 90 | ° | **À CALIBRER (J8quater)** | écart max entre le **regard aplati XY** et la **direction de déplacement le long du mur** avant décrochage (**D56**). En deçà, on peut viser librement — c'est ce qui permet de **tirer en wall ride**. Précalculée en cosinus au `BeginPlay` (`TuneDetachLookCos`), comparaison par `dot`, jamais par yaw brut (leçon **D53**) |
| `WallRide_DetachHoldTime` | 0.1 | s | **VALIDÉ 2026-08-19** | **J6** — durée de maintien avant décrochage volontaire. **Ne s'applique qu'à `InputAway`** : la sortie `LookAway` est immédiate (**D56**) |
| `WallRide_MissedTraceTolerance` | 2 | — | À CALIBRER | **J6** — évaluations négatives consécutives avant de lâcher le mur (anti-flicker sur les joints de modules) |

Surfaces éligibles : object type **`WallRideSurface`** (cf. `Docs/06_CONVENTIONS.md §7`).
Pas de wall ride sur les props ni sur les ennemis.

> **⚠️ Il n'existe qu'UNE clé de seuil d'input de décrochage : `WallRide_DetachDotThreshold`.**
> Le correctif du J8quater demandait une clé `WallRide_DetachInputDot` — elle aurait fait **doublon**
> avec celle-ci, qui existe et est câblée depuis le J6. La clé existante a été **réutilisée et
> retunée** à la valeur demandée (0.5). Ne pas en créer une seconde.

> Le wall ride réutilise aussi `Capsule_Radius`, `Capsule_HalfHeight`, `MaxStepHeight` (§2),
> `Speed_HardCap` (§3), `MomentumDecay_GraceTime` (§3), `Input_MoveDeadZone` (§3) et `Gravity` (§2).
> `Capsule_HalfHeight + MaxStepHeight` = **138 uu** sert de portée à la trace de sol qui met fin au
> ride (**D45**) — même calibrage que la trace de pente du slide (`12_PIEGES_OUTILLAGE §6.8`).

---

## 10. Perte de vitesse (punition)

| Événement | Perte | Statut | Note |
|---|---|---|---|
| Projectile ennemi encaissé | **−45 %** de la vitesse actuelle | À CALIBRER | GDD §15 : ça doit faire mal |
| Melee ennemi encaissé | −60 % | À CALIBRER | |
| Collision frontale (angle > 60°) à > 2500 uu/s | −50 % + camera shake | À CALIBRER | |
| Collision rasante (angle < 30°) | 0 % (on glisse le long) | À CALIBRER | GDD §16 |
| `SpeedLoss_Collision_MidAngle` (30°–60°) | `Lerp(0, 0.50, InverseLerp(30, 60, Angle))` | À CALIBRER | zone intermédiaire, transition continue |
| Arrêt volontaire (relâcher input) | `MomentumDecayRate` | À CALIBRER | |
| Chute hors niveau | reset checkpoint | — | |
| `SpeedLoss_RecoveryGrace` | 0.5 s sans décroissance après un hit | À CALIBRER | permet de rebondir |

**Principe GDD §15** : *erreur = perte de vitesse*, jamais *erreur = mort immédiate*.

---

## 11. Laser

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `Laser_Damage_Body` | **50** | pv | À CALIBRER | **2 tirs sur un Grunt (100 pv).** 34 → 50 le 2026-08-20 sur retour de Louis : « j'aimerais vraiment plutôt tuer en deux coups ». 3 tirs cassaient le rythme en course. |
| `Laser_Damage_Head` | **150** | pv | À CALIBRER | **dérivé** de `50 × 3.0`. One-shot Grunt garanti (GDD §23), avec 50 pv de marge. |
| `Laser_HeadshotMultiplier` | 3.0 | × | À CALIBRER | alternative au chiffre absolu |
| `Laser_Range` | 15000 | uu | À CALIBRER | 150 m |
| `Laser_FireCooldown` | 0.18 | s | À CALIBRER | ~5.5 tirs/s max, semi-auto |
| `Laser_TraceRadius` | **12** | uu | À CALIBRER | **Rayon du sphere trace UNIQUE du tir** (`SPEC_COMBAT §11`, §3.3). `0` = line trace pur. C'est la seule aide à la visée du jeu : le tir est simplement **épaissi**, il n'y a ni seconde passe, ni réduction de dégâts, ni headshot refusé — un headshot obtenu dans le rayon vaut **150 pv pleins**. **`25 → 12` le 2026-08-20 (J8nonies)** : 25 avait été choisi pour l'ancien design d'assistance et n'a jamais été jugé en jeu ; sur un corps de 60 uu de large, 25 de rayon ajoute presque la moitié de la cible de chaque côté — « aberrant, ça se verrait trop ». **12 est LE curseur de la mercy** : monter vers **20** si c'est trop sec (impression de toucher sans toucher), descendre vers **6** si des tirs manifestement ratés touchent quand même. Plafond dur : le rayon d'une capsule ennemie, **34**. Mesuré en PIE à 12 : tir à **8 uu** du corps → `−50` ; tir à **30 uu** → `0`. |
| `Laser_Spread` | 0 | ° | À CALIBRER | **précision parfaite, c'est un laser** |
| `Laser_RecoilPitch` | 1.2 | ° | À CALIBRER | remonte, retour auto |
| `Recoil_ReturnInterpSpeed` | 12 | /s | À CALIBRER | vitesse de retour du kick caméra |

### Heat

> **Refondu le 2026-08-20 — `11_ARBITRAGES D58`.** La chaleur **ne bloque plus jamais le tir**.
> C'est une **jauge de discipline de tir** : elle monte sur les tirs **ratés**, se rachète par
> les headshots et par la vitesse, et son seul effet est une **perte de style** (`§14`,
> `Style_Loss_Heat`). Aucune décroissance passive : le refroidissement se **mérite**.
> Modèle complet : `SPEC_COMBAT §4`.

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `Heat_Max` | 100 | — | À CALIBRER | plafond de la jauge. `CurrentHeat >= Heat_Max` = état `Overheated` = pénalité de style **au maximum**, jamais un verrou de tir |
| `Heat_WarningThreshold` | 75 | — | À CALIBRER | seuil d'entrée en `Warning` **et** seuil d'application de `Style_Loss_Heat` (`§14`). Déclenche aussi le feedback UI/son |
| `Heat_PerMissedShot` | **11** | — | **[À CALIBRER]** | **montée — uniquement sur un tir RATÉ**, c'est-à-dire un tir dont le trace ne touche aucun acteur implémentant `BPI_Damageable` (mur, décor, ou rien du tout). **Un tir qui touche une cible ne chauffe pas du tout.** Valeur héritée de `Heat_PerShot`, à rejuger : la fréquence des tirs ratés n'est pas celle des tirs |
| `Heat_CoolPerHeadshot` | **25** | — | **[À CALIBRER]** | **puits n°1 — montant fixe retiré à chaque headshot.** Le rachat est un acte de précision, pas d'attente. Monter si la jauge reste collée en haut malgré une bonne visée |
| `Heat_CoolRateAtSpeed` | **20** | /s | **[À CALIBRER]** | **puits n°2 — refroidissement continu tant que la vitesse horizontale dépasse `Heat_CoolSpeedThreshold`.** En dessous du seuil : **zéro** refroidissement |
| `Heat_CoolSpeedThreshold` | **3000** | uu/s | **[À CALIBRER]** | seuil d'activation de `Heat_CoolRateAtSpeed`. **Volontairement identique au seuil de `Style_Gain_HighSpeedSustain` (`§14`)** — une seule règle à retenir pour le joueur : *au-dessus de 3000, tu gagnes du style **et** ton arme refroidit*. **Les deux valeurs se déplacent ensemble** : en changer une sans l'autre casse la règle et n'a aucun intérêt de design |
| `Heat_TickInterval` | 0.05 | s | À CALIBRER | fréquence du timer de chaleur (20 Hz) : c'est lui qui applique `Heat_CoolRateAtSpeed` et `Style_Loss_Heat`. **Jamais en Tick** |
| `Heat_PerShot` | 11 | — | ⛔ **INACTIVE — D58** | remplacée par `Heat_PerMissedShot`. Un tir qui touche ne chauffe plus. **Le champ `HeatPerShot` reste en place dans `PDA_WeaponData` et renseigné dans `DA_Weapon_Laser` : plus aucun code ne doit le lire.** |
| `Heat_DecayRate` | 45 | /s | ⛔ **INACTIVE — D58** | **il n'y a plus de décroissance passive.** Le refroidissement se mérite (`Heat_CoolPerHeadshot`, `Heat_CoolRateAtSpeed`). Champ inerte dans `PDA_WeaponData` / `DA_Weapon_Laser` |
| `Heat_DecayDelay` | 0.5 | s | ⛔ **INACTIVE — D58** | plus de décroissance passive, donc plus de délai avant décroissance. Champ inerte |
| `Heat_OverheatDuration` | 1.5 | s | ⛔ **INACTIVE — D58** | **c'était LE verrou de tir de 1.5 s, supprimé.** Il était la seule interruption du jeu, en contradiction avec `SPEC_COMBAT §1`. Champ inerte |
| `Heat_OverheatExitThreshold` | 25 | — | ⛔ **INACTIVE — D58** | sans verrou, il n'y a plus de sortie de verrou à conditionner. Champ inerte |
| `Heat_OverheatDecayMultiplier` | 1.5 | × | ⛔ **INACTIVE — D58** | multipliait une décroissance qui n'existe plus. Champ inerte |

**Rythme visé** : `Heat_Max / Heat_PerMissedShot` ≈ **9 tirs ratés** avant la pénalité de style maximale,
et `Heat_WarningThreshold / Heat_PerMissedShot` ≈ **7 tirs ratés** avant qu'elle commence à s'appliquer.
Le joueur qui touche ce qu'il vise ne voit **jamais** la jauge bouger. Celui qui arrose en tenant la
détente sur des murs paie en style — pas en temps d'attente. Si la jauge ne monte jamais en playtest,
**monter `Heat_PerMissedShot`** ; si elle reste collée en haut, regarder d'abord les puits
(`Heat_CoolPerHeadshot`, `Heat_CoolRateAtSpeed`) avant de baisser la montée.

> ### ⛔ D58 — le verrou d'overheat est supprimé (2026-08-20)
>
> Les 6 clés marquées `INACTIVE` ci-dessus décrivaient un modèle où l'arme se bloquait pendant
> `Heat_OverheatDuration`. **Elles ne sont pas supprimées** — même convention que `Dash_GravityScale`
> (`D31`) et les `BHop_*` (`D52`) : une clé morte qu'on efface revient un jour sous un autre nom.
> Elles **existent comme propriétés de `PDA_WeaponData`** et sont **renseignées dans
> `DA_Weapon_Laser`** ; elles y restent, **inertes**. Aucun Blueprint ne doit les lire.
> Raison de la suppression : `SPEC_COMBAT §1` pose que *« le combat est un sous-produit du mouvement,
> jamais son interruption »*, et le verrou de tir était la **seule interruption du jeu**.

**Overcharge (upgrade)** : premier tir après refroidissement complet (`Heat = 0`) → `×2.0` dégâts. [À CALIBRER]
*(Toujours valide sous D58 : `Heat = 0` reste atteignable — il se mérite au lieu de s'attendre.)*

> **Précision** : `Laser_Damage_Head` est **dérivé** de `Laser_Damage_Body × Laser_HeadshotMultiplier`.
> La source de vérité est le **multiplicateur** ; la valeur absolue n'est là que comme repère de lecture.

---

## 12. Melee

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `Melee_Damage` | 60 | pv | À CALIBRER | |
| `Melee_Range` | **400** | uu | **VALIDÉ** | 220 → 400 au 5ᵉ playtest : *« il faut vraiment être collé, avec la vitesse ça casse un peu le rythme »* |
| `Melee_Radius` | **120** | uu | **VALIDÉ** | sphere trace — 60 → 120. **Portée utile = `Range + Radius + rayon de la cible`**, soit ~590 uu contre ~350 : on peut frapper en passant au lieu de devoir s'arrêter. ⚠️ Le trace ne teste **aucune occlusion** (même choix qu'au J8nonies pour le laser) : à très grand rayon on finirait par frapper à travers une cloison fine. 120 est le plafond raisonnable sur un module de grille |
| `Melee_Cooldown` | 0.55 | s | À CALIBRER | |
| `Melee_WindupTime` | 0.06 | s | À CALIBRER | quasi instantané |
| `Melee_Knockback` | **2700** | uu/s | **VALIDÉ** | **norme purement HORIZONTALE** (`D63`). ⚠️ **Ne pas lire cette valeur comme « la force »** : la portée dépend d'elle **et** de `Knockback_AirDrag`. À `k = 2.5` il fallait 5500 pour 1720 uu ; à `k = 0.6` il suffit de **2700 pour 2342 uu**. La chute du nombre est une baisse de la traînée, pas de la force (`D65`) |
| `Melee_KnockbackUp` | **600** | uu/s | **VALIDÉ** | **plancher vertical**, appliqué quelle que soit la visée. 300 → 600 au `D65` : à 300 l'apex faisait 46 uu, l'arc était **invisible** et l'éjection rasait le sol. À 600 : `t_air = 1.22 s`, apex **184 uu**. C'est aussi lui qui fixe le temps de vol, donc la cible de `1/Knockback_AirDrag` |
| `Melee_KnockbackPitchBoost` | 500 | uu/s | **VALIDÉ** | **`D64`** — vertical **ajouté** proportionnellement à `sin(pitch de visée)`, borné à `[0°, 90°]` : viser à plat n'ajoute rien, viser le zénith ajoute la clé entière. C'est le curseur de *« il rase un peu trop le sol quand on vise haut »*. **Il ne retire jamais rien à l'horizontale** — les deux axes sont indépendants, c'est ce qui empêche `D63` de revenir. Visée pleine hauteur : `Z = 800 uu/s`, apex **326 uu**, vol 1.63 s (contre 4900 uu avant `D63`) |
| `Melee_KnockbackSpeedInfluence` | **1.0** | — | **[À CALIBRER] — ajoutée au J14d (`D74`)** | Dosage du knockback **par la vitesse du joueur**. `0` = **retour arrière exact**, comportement `D65` bit-à-bit (démonstration dans `SPEC_COMBAT §7.2`) · `1` = pleine proportionnalité (le multiplicateur suit `HSpeed / SpeedRef`) · `0.5` = demi-effet. **C'est le seul curseur à toucher en premier** si l'effet est trop fort ou trop faible |
| `Melee_KnockbackSpeedRef` | **2000** | uu/s | **[À CALIBRER] — ajoutée au J14d (`D74`)** | Vitesse **pivot** : celle à laquelle le multiplicateur vaut **exactement 1**, donc celle à laquelle le ressenti validé aux 4 playtests de `D61`→`D65` est **strictement inchangé**, quelle que soit l'influence. Calée sur la **croisière réelle mesurée** — Louis, 2026-08-23 : *« en moyenne j'ai l'impression de tourner aux alentours des 1900 2300 »*. **Doit rester > 0** (à 0, `SafeDivide` rend 0 et le multiplicateur tombe à `1 − Influence`) |
| `Melee_KnockbackSpeedMultMin` | **0.5** | — | **[À CALIBRER] — ajoutée au J14d (`D74`)** | Plancher du multiplicateur. Empêche qu'un joueur **à l'arrêt** annule le knockback. **Doit rester ≤ 1**, sinon `Influence = 0` cesse d'être neutre |
| `Melee_KnockbackSpeedMultMax` | **1.6** | — | **[À CALIBRER] — ajoutée au J14d (`D74`)** | Plafond du multiplicateur, atteint dès **3200 uu/s**. Empêche qu'un pic de dash à 5000 envoie l'ennemi hors du niveau. **Doit rester ≥ 1**, même raison. ⚠️ **C'est lui qui borne la portée maximale** : à 1.6 la norme plafonne à `2700 × 1.6 = 4320 uu/s`, soit ~3735 uu de portée à visée plate |
| `Melee_HitStop` | 0.06 | s | À CALIBRER | time dilation 0.05 |
| `WallSlam_MinImpactSpeed` | **700** | uu/s | **VALIDÉ** | seuil de dégâts muraux. 1500 → 900 (`D61`) → **700** (`D65`) : il doit rester **sous la vitesse de fin de vol la plus basse** (702 uu/s au zénith), sinon le slam cesse silencieusement de fonctionner en fin de trajectoire de lob. Contrôle : `Melee_Knockback × e^(−AirDrag × t_air_max)` |
| `WallSlam_Damage` | 200 | pv | À CALIBRER | **tue tout sauf le Tank** |
| `WallSlam_DamagePerSpeed` | 0.08 | pv / (uu/s) | À CALIBRER | **pente** : dégâts = `Speed × cette valeur` |
| `Knockback_MaxFlightTime` | **2.5** | s | À CALIBRER | durée max de l'état « en vol » vulnérable au slam. **C'est un anti-blocage, pas un curseur de gameplay** (`SPEC_COMBAT §7.4`) : il doit rester **au-dessus** du temps de vol le plus long (2.24 s au zénith), sinon il coupe la fenêtre de slam en plein vol. Relevé de 1.2 au `D65`, quand `Melee_KnockbackUp` a doublé |
| `Knockback_RecoverTime` | 0.8 | s | **INACTIVE** | relevé après atterrissage sans impact mural — **aucune anim de relevé n'existe (J13)**, la clé n'est lue par personne |
| `Melee_SelfPropulsion` | 0 | uu/s | EXPÉRIMENTAL | hors MVP (GDD §26) — **lue par personne** |

> **Précision** : `WallSlam_Damage` est le **plafond**, `WallSlam_DamagePerSpeed` la **pente**.
> Formule : `Damage = Min(WallSlam_Damage, ImpactSpeed × WallSlam_DamagePerSpeed)`.

> ### `D74` — le knockback est proportionnel à la vitesse du joueur (J14d, 2026-08-23)
>
> Demande de Louis : *« quand on pousse un ennemi il soit propulsé proportionnellement à ma speed,
> genre si on le pousse à 1500 uu/s il part beaucoup moins loin qu'à 3000 »*.
> Formule complète et démonstration de non-régression : **`SPEC_COMBAT §7.2`**.
>
> **Seule la norme HORIZONTALE est multipliée.** `Melee_KnockbackUp` et le `Lift` de `D64` ne sont
> **pas** touchés — c'est ce qui garantit que `t_air` est inchangé, donc que la règle
> **`1/Knockback_AirDrag ≥ t_air`** posée par `D65` tient **par construction** et non par recalibrage.
>
> Table du multiplicateur aux valeurs livrées (`Influence = 1`, `Ref = 2000`, bornes `[0.5 ; 1.6]`) —
> portée calculée à visée plate (`t_air = 1.22 s`, `AirDrag = 0.6`, `d = v₀/k × (1 − e^(−k·t_air))`) :
>
> | `HSpeed` joueur | Multiplicateur | Norme (uu/s) | Portée (uu) |
> |---|---|---|---|
> | 0 (arrêt) | **0.50** (plancher) | 1350 | 1168 |
> | 1500 | 0.75 | 2025 | 1752 |
> | 1900 (bas de croisière) | 0.95 | 2565 | 2219 |
> | **2000 (`SpeedRef`)** | **1.00** | **2700** | **2336** ← ressenti `D65` **inchangé** |
> | 2300 (haut de croisière) | 1.15 | 3105 | 2687 |
> | 3000 | 1.50 | 4050 | 3503 |
> | ≥ 3200 | **1.60** (plafond) | 4320 | 3737 |
>
> La demande littérale de Louis est satisfaite : **1500 → 1752 uu contre 3000 → 3503 uu**, soit
> exactement le **double** de portée.
>
> ⚠️ **Conséquence signalée, pas masquée — le seuil de wall slam suit le multiplicateur.**
> La vitesse d'impact en **fin** de vol vaut `Norme × e^(−AirDrag × t_air)`. À visée plate :
> `Mult = 1.0` → 1299 uu/s · `Mult = 1.6` → 2078 uu/s · **`Mult = 0.5` → 649 uu/s, soit sous
> `WallSlam_MinImpactSpeed` (700)**. Autrement dit : pousser un ennemi **à l'arrêt** contre un mur
> situé à portée **maximale** ne fera plus de dégâts de slam. Les murs à portée courte ou moyenne ne
> sont pas concernés (la vitesse y est bien plus haute). **C'est cohérent avec le design — une
> poussée molle ne doit pas écraser — mais c'est un changement de comportement : à valider en jeu.**
> Curseur si le cas gêne : remonter `Melee_KnockbackSpeedMultMin` de `0.5` à `0.6`
> (→ 779 uu/s, au-dessus du seuil).

> **Où vivent ces clés — J11, 2026-08-21.** Le melee n'a **pas** de DataAsset, et n'en a jamais eu
> dans `08_DATA_SCHEMAS`. Les 8 clés `Melee_*` sont des variables `Instance Editable` catégorie
> `Melee` sur **`BPC_Melee`** ; les clés de knockback reçu vivent sur **`BPC_KnockbackReceiver`**,
> catégorie `Knockback`. C'est la seconde voie prévue par **R3** (« DataAssets **ou** variables
> `Instance Editable` + `Category` »), précédent `BPC_Heat.StyleLossHeatPerSecond` au J9.
> ⚠️ Elles sont écrites **sur le template SCS de l'hôte autant que sur le CDO** (`12_PIEGES §5.42`)
> et **relues sur l'instance PIE**, jamais sur l'asset seul.
>
> **`D60`** — `WallSlam_MinImpactSpeed` ne garde **plus** le décollage : c'est `Knockback_MinImpulse`
> (§13) qui le fait, et elle ne garde plus que les **dégâts muraux**. Les deux clés existaient et
> disaient la même chose. Voir `SPEC_COMBAT §7.2`.
>
> ⚠️ **Aucune de ces valeurs n'a été jouée.** Les 4 curseurs les plus probables au premier playtest :
> `Melee_Range` (220 — court, c'est volontaire), `Melee_Knockback` (3500 — le seul qui décide si le
> wall slam est spectaculaire ou mou), `Melee_Cooldown` (0.55) et `WallSlam_DamagePerSpeed` (0.08 —
> à 3500 uu/s il plafonne déjà à `WallSlam_Damage`, donc **la pente ne se voit pas encore**).

> **`Corpse_LifeSpan` a été supprimée** (`11_ARBITRAGES D24`). Il n'y a pas de cadavre :
> à la mort, l'ennemi joue un dissolve puis est détruit. Le **seul** délai est
> **`Death_DissolveDuration`** (§13, *Comportement & budget IA*). Aucun ragdoll, jamais (D5).

---

## 13. Ennemis

| | Grunt | Shooter | Tank |
|---|---|---|---|
| `MaxHealth` | 100 | 80 | 400 |
| Headshot = kill | **oui** | oui | non (×3 dmg) |
| `MoveSpeed` | **700** | 350 | **350** |
| `DetectionRange` | **6000** | 5000 | 3500 |
| `AttackRange` | **700** (charge) | 4500 | **700** |
| `AttackCooldown` | 1.5 s | 2.2 s | 2.5 s |
| `Damage` | 12 | 15 | **80** |
| Perte de vitesse infligée | −45 % | −45 % | −60 % |
| `ScoreBase` | 100 | 150 | 400 |
| `TimeToKill` cible | < 0.3 s | < 0.4 s | < 2 s |

Toutes ces valeurs : **À CALIBRER**. Elles vivent dans `DA_Enemy_*` (cf. `Docs/08_DATA_SCHEMAS.md`).

> **Colonne Grunt relue sur `DA_Enemy_Grunt` le 2026-08-24.** Trois écarts entre ce tableau et
> l'asset, dont deux qui traînaient depuis le J13 :
> `MoveSpeed` annonçait **550**, l'asset porte **700** · `AttackRange` annonçait **200**, l'asset
> porte **700** · `DetectionRange` **3000 → 6000**, changée ce jour (ci-dessous).
> Le tableau est aligné sur l'asset, qui fait foi. **La colonne Shooter n'a pas été relue** —
> à faire quand cet archétype sera rejoué.
>
> **Colonne Tank relue sur `DA_Enemy_Tank` le 2026-08-24 (J17quater), ligne par ligne.**
> Deux écarts corrigés ci-dessus : `MoveSpeed` annonçait **150**, l'asset porte **350** (playtest du
> matin) · `AttackRange` annonçait **350**, l'asset portait **150** et passe à **400** ce jour.
> Les 6 autres lignes de la colonne étaient exactes (`MaxHealth 400` · `DetectionRange 3500` ·
> `AttackCooldown 2.5` · `Damage 30` · `−60 %` · `ScoreBase 400`).
>
> **Recalibrage du 2026-08-24 au soir (J17quinquies), après le playtest de l'onde de choc.**
> `AttackRange` **400 → 700** · `Damage` **30 → 80**. Les deux sont des demandes explicites de Louis.
> ⚠️ `Damage 80` sur un joueur à **100 PV** : deux slams encaissés = mort. C'est assumé mais c'est
> le chiffre à surveiller au playtest. Les 4 autres clés du Tank tranchées manette en main le matin
> (`moveSpeed 350` · `attackWindupTime 1.2` · `attackDuration 0.467` · `attackCooldown 2.5`)
> **n'ont pas été touchées** — relues après écriture pour le prouver.

### Hitbox — corps et tête (`BP_EnemyBase`)

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
> 📍 **Ces 6 clés vivent dans `PDA_EnemyData`, catégorie `Silhouette`** — donc **per-archétype** :
> le Shooter et le Tank auront leurs propres valeurs sans toucher au code.
> `BP_EnemyBase.ApplyEnemyVisuals` les lit au Construction Script.
> **Elles se règlent dans `DA_Enemy_Grunt`, comme tout le reste** (R3).
>
> Elles étaient des **littéraux en dur** dans le graphe jusqu'au 2026-08-21 — entorse à R3
> corrigée le soir même, sur demande de Louis. **Prouvé par mesure**, pas par relecture :
> `capsuleRadius` posé à `71` sur le DataAsset + recompilation → l'acteur du sandbox lit `71` ;
> restauré à `70` → il lit `70`.
>
> ⚠️ **Un changement de DataAsset n'atteint pas seul les acteurs déjà posés** : le Construction
> Script ne se relance qu'à la recompilation du Blueprint (ou à un déplacement de l'acteur).
> C'est ce qui rend `§5.75` inopérant ici — au bon sens du terme : **une recompilation met les
> 6 Grunts du sandbox à jour d'un coup**, sans les reposer.
>
> ⚠️ Les valeurs ci-dessous ont été **relevées dans le graphe** le 2026-08-21. Les précédentes
> (`MeshScale 2.0`, `HeadHitboxRadius 22.5`, `HeadHitboxHeight 165`, `CapsuleHalfHeight 150`)
> étaient **fausses depuis un moment** : la doc avait dérivé du code.

| `Enemy_MeshScale` | **1.0** | — | **VALIDÉ** | `RelativeScale3D` du `SkeletalMeshComponent`. **`2.0 → 1.0` le 2026-08-21** : `SK_Enemy_Grunt` fait désormais 360 uu nativement (J12bis). ⚠️ La `HeadHitbox` est **enfant du mesh** et en hérite — mesuré, pas supposé. Elle doit porter `RelativeScale3D = 1` **posée explicitement** (`12_PIEGES §5.64`) |
| `Enemy_MeshOffsetZ` | **−180** | uu | **VALIDÉ** | `RelativeLocation.Z` du mesh : pose les pieds au bas de la capsule |
| `Enemy_CapsuleRadius` | **70** | uu | À CALIBRER | rayon de la capsule = **hitbox corps** |
| `Enemy_CapsuleHalfHeight` | **180** | uu | À CALIBRER | la capsule fait **360 uu**, elle couvre donc toute la silhouette. *(La doc disait `150` et « s'arrête au cou » — le graphe dit `180` depuis toujours.)* |
| `Enemy_HeadHitboxRadius` | **86** | uu | **VALIDÉ** | **`43 → 86` le 2026-08-21**, pour compenser exactement la perte du ×2 hérité. Effet en monde **inchangé : 86 uu**. C'est **le** curseur du headshot |
| `Enemy_HeadHitboxHeight` | **316** | uu | **VALIDÉ** | **`158 → 316` le 2026-08-21**, même raison. Centre à **316 uu au-dessus des pieds**, inchangé en monde |

> ✅ **Migration 360 uu terminée le 2026-08-21 (J12bis).** Mesh réimporté à 360 uu natifs,
> `MeshScale` à `1`, `HeadHitbox` doublée pour compenser. **La géométrie en monde est identique
> à celle du 2026-08-20** — vérifiée sur acteur : pieds à `Z−180`, sommet de hitbox à `Z+222`.
> Taille, headshot et animations **validés en jeu par Louis**.
> `PHYS_Enemy_Grunt` mis à ×200 (21 corps) et `Death_RagdollDuration` remis à **1.5**.

> **Pourquoi la capsule s'arrête au cou.** Un trace ne rend que le premier bloquant, donc une sphère
> centrée sur l'axe de la capsule n'est touchable que **là où elle déborde latéralement** :
> zone de tête = `h ± sqrt(R² − r²)`. Tant que la capsule couvrait la tête (`r = 70`), il fallait
> `R > 70` pour qu'un headshot existe — c'est-à-dire une hitbox de tête **plus large que tout le
> corps** (172 uu contre 140). **Aucune valeur de `R` ne donnait une tête de taille crédible.**
>
> En arrêtant la capsule à `Z 300`, la sphère ne concurrence plus rien au-dessus : **sa taille
> devient libre**. Mesuré en PIE : `R = 45`, centre `Z 331.6`, sommet de capsule `Z 301.6` →
> zone de headshot **`Z 296.6 → 375.6`** (79 uu de haut, 90 uu de large), soit plus étroite que
> les épaules. Retour de Louis sur la version précédente : *« beaucoup trop permissive, ça dépasse
> beaucoup trop »*.
>
> **Contrepartie assumée** : au-dessus de `Z 300`, un tir qui rate la sphère de 45 ne touche
> **plus rien** — il n'est plus absorbé par la capsule et compté en body shot. Rater la tête est
> un miss. Si c'est trop sec à 3000 uu/s, **monter `Enemy_HeadHitboxRadius`** (55 local = 110 monde
> serait très permissif) ; c'est désormais un vrai curseur, sans plancher imposé par la capsule.
>
> ⚠️ **C'est l'échelle qui a réglé le vrai bug, pas le rayon.** À l'échelle 1 la zone de tête était
> `Z 133 → 183`, or **l'œil du joueur est à `Z ≈ 152`** (capsule 88 + caméra ~64) : tirer à
> l'horizontale tombait *toujours* dans la zone de tête, donc **tout tir était un headshot et
> tuait en un coup**. Ce n'était ni un défaut de hitbox ni le piège `§6.23` — c'était un ennemi
> **à hauteur d'yeux**. Constaté par Louis manche en main le 2026-08-20. À 360 uu, viser à
> l'horizontale touche le corps et le headshot demande de lever les yeux.
>
> **Écart assumé vs `SPEC_ART_DIRECTION §9.3`** (qui fiche le Grunt à 180 uu) : tranché par Louis
> au playtest. Si la fiche fait autorité, c'est le mesh qu'il faut re-modéliser, pas l'échelle
> qu'il faut annuler — l'ennemi doit rester nettement plus grand que le joueur.

### Silhouette du Shooter — mesurée sur le mesh, à poser dans `DA_Enemy_Shooter` (J13)

`SK_Enemy_Shooter` existe depuis le **2026-08-21** : `60,2 × 114,9 × 360,0 uu`, 1688 tris,
même squelette et **mêmes positions d'os** que le Grunt (vérifié : 0 écart sur les 34 nœuds du FBX).
Les 6 clés `Silhouette` de son DataAsset découlent donc de celles du Grunt, sauf le rayon de capsule :

| Clé | Valeur | Statut | Pourquoi |
|---|---|---|---|
| `MeshScale` | **1.0** | À CALIBRER | le mesh porte sa taille de jeu, comme le Grunt |
| `MeshOffsetZ` | **−180** | À CALIBRER | identique — même hauteur, mêmes pieds à `z = 0.000` |
| `CapsuleHalfHeight` | **180** | À CALIBRER | identique — le Shooter fait 360 uu lui aussi |
| `CapsuleRadius` | **58** | **À CALIBRER** | le Grunt fait 140 de large et porte `70` ; le Shooter fait **115**. `58` couvre le corps et le gros du canon ; **la bouche du canon dépasse et n'est pas touchable**, ce qui est voulu — on tire sur le corps, pas sur l'arme. Si le Shooter devient frustrant à toucher à 3000 uu/s, **c'est ce chiffre qu'on monte**, jamais les dégâts |
| `HeadHitboxRadius` | **86** | À CALIBRER | os `head` identique ; la tête du Shooter est même un peu plus étroite (±16,1 contre ±17,5) |
| `HeadHitboxHeight` | **316** | À CALIBRER | idem — headshot = kill sur le Shooter aussi (`§13`) |

> ⚠️ **Aucune de ces valeurs n'a été posée dans UE** : le mesh n'est pas encore importé et
> `DA_Enemy_Shooter` n'existe pas. Ce sont des **valeurs dérivées d'une mesure sur le `.blend`**,
> pas des valeurs constatées en jeu — elles se vérifient au J13 comme celles du Grunt l'ont été
> (poser, recompiler, relire sur un acteur du niveau, cf. `12_PIEGES §5.87`).

### Cadence des cycles de marche — mesurée, à réconcilier avec `MoveSpeed`

Un cycle de locomotion joué à une vitesse qui ne correspond pas à `MoveSpeed` fait **patiner les
pieds**. Écart relevé le 2026-08-21, en mesurant l'écartement maximal des pieds sur chaque cycle :

| Clip | Foulée (en jeu) | Vitesse implicite | `MoveSpeed` visé | Facteur de lecture |
|---|---|---|---|---|
| `A_Enemy_Run` | 186 uu | **466 uu/s** | 550 (Grunt) | **1.18** — quasi juste |
| `A_Enemy_Walk` | 121 uu | **181 uu/s** | 550 (Grunt) | 3.03 — normal, c'est le bas d'un blendspace |
| `A_Tank_Walk` | 109 uu *(×1.44)* | **136 uu/s** | **150** (Tank) | **1.10** ✅ |

✅ **Tranché le 2026-08-21 : `MoveSpeed` du Tank passe de `250` à `150`.** Jouer sa marche lourde à
`1.84×` aurait détruit exactement ce qu'elle transporte — le poids. Les deux autres leviers étaient
d'allonger la foulée (mais des grands pas allègent) ou d'assumer le patinage (`1.84×` se voit).
Baisser la vitesse sert **en plus** le fantasme du *péage* (`SPEC_ENEMIES §6` : *« il ne vous tue pas,
il vous coûte du temps »*) : un Tank plus lent est plus facile à contourner et plus coûteux à affronter.
Il reste `1.10×` de facteur de lecture, soit **moins que `A_Enemy_Run`** (`1.18×`), déjà validé en jeu.

⚠️ **Conséquence à surveiller au playtest** : à `150 uu/s` le Tank met **3,5 s** à parcourir 518 uu,
soit sa propre hauteur. S'il devient un décor inoffensif au lieu d'une menace, **remonter vers 200**
et accepter `1.47×` — c'est le seul curseur, et il ne touche à aucun autre système.

#### ⛔ Le pari du 2026-08-21 a été perdu au playtest — la ligne `A_Tank_Walk` ci-dessus est périmée

Le playtest du **2026-08-24** a fait remonter `MoveSpeed` du Tank de `150` à **`350`**
(*« il faut qu'il se déplace au moins deux fois plus vite »*, cf. journal des changements). La colonne
« `MoveSpeed` visé = 150 » et le facteur `1.10` de la ligne `A_Tank_Walk` ne valent donc plus :

| Clip | Vitesse implicite | `MoveSpeed` réel (2026-08-24) | Facteur de lecture réel |
|---|---|---|---|
| `A_Tank_Walk` | **136 uu/s** | **350** (Tank) | **2.574** |

**`MoveSpeed = 350` ne se retouche pas pour arranger l'animation** : c'est une valeur de gameplay
tranchée manette en main. C'est donc l'animation qui s'aligne.

| Clé | Valeur | Unité | Statut | Où elle vit |
|---|---|---|---|---|
| `Tank_WalkStrideSpeed` | **136** | uu/s | ⚠️ À CALIBRER | **littéral de pin** dans `ABP_Enemy:AnimGraph`, nœud `Utilities\|Operators\|Divide` qui alimente le `PlayRate` de `A_Tank_Walk` |

**Décision (J17ter) : le `PlayRate` d'`A_Tank_Walk` n'est pas figé, il est calculé.** Le pin `PlayRate`
du Sequence Player est exposé et alimenté par `Speed / Tank_WalkStrideSpeed`, où `Speed` est la variable
déjà mise à jour chaque frame par l'`EventGraph` d'`ABP_Enemy` (`VectorLengthXY(GetVelocity)`).

Conséquences :
- à `350 uu/s` le cycle est lu à **`2.574×`** — automatiquement, sans littéral de vitesse recopié ;
- si Louis retouche `MoveSpeed`, **l'animation suit sans qu'on retouche l'AnimGraph** — la dérive
  silencieuse « MoveSpeed retuné, pieds qui patinent » ne peut plus revenir ;
- pendant l'accélération du Tank, le cycle ralentit avec lui au lieu de patiner.

⚠️ **Ce que ça ne règle pas, et qu'il faut juger en jeu** : un cycle de marche lourde lu à `2.574×`
**ne patine plus, mais il trottine**. Le poids que `A_Tank_Walk` transporte (l'argument de 2026-08-21)
est cette fois attaqué par la **cadence**, pas par le glissement. Les deux seuls curseurs restants,
si le rendu déçoit :
1. **rallonger la foulée** dans le `.blend` (des grands pas allègent — écarté en 2026-08-21) ;
2. **plafonner le `PlayRate`** (`playRateScaleBiasClampConstants.bClampResult` sur le nœud) et assumer
   un patinage résiduel au-delà du plafond.

`Tank_WalkStrideSpeed` est un littéral de pin et non une variable exposée, **par cohérence avec le seuil
`10.0` du fond de cascade du même graphe** (`Speed > 10` → Run) : c'est la convention déjà en place dans
ce graphe, et un littéral ne peut pas valoir `0` par accident — ce qu'un défaut de variable non
sérialisé peut faire (`12_PIEGES §5.162`), ce qui donnerait ici une division par zéro.

### Silhouette du Tank — mesurée sur le mesh, à poser dans `DA_Enemy_Tank`

`SK_Enemy_Tank` existe depuis le **2026-08-21** : `94,0 × 180,0 × 360,0 uu` **natifs**, 2200 tris,
ratio L/H **0.500** (fiche `§9.3` : 0.50). Même squelette, mêmes positions d'os que le Grunt
(0 écart sur les 34 nœuds du FBX).

> ⚠️ **Le Tank est le seul ennemi à `MeshScale ≠ 1`, et c'est volontaire.** Sa hauteur de fiche
> (`260` contre `180`) est le signal qui le rend identifiable à 4000 uu ; la rendre par un
> remodelage exigerait un squelette aux os étirés, donc une pose de référence divergente et un
> Physics Asset propre — exactement ce que `12_PIEGES §5.85` et `§5.83` rendent coûteux.
> **`MeshScale = 1.44` reste la solution de `SPEC_ART_DIRECTION §9.5`**, et toutes les clés
> ci-dessous en découlent. ⚠️ Conséquence à ne pas oublier : `HeadHitbox` est **enfant du mesh**,
> donc ses valeurs **locales** sont déjà multipliées par `1.44` — elles ne se redoublent pas.

| Clé | Valeur | Statut | Pourquoi |
|---|---|---|---|
| `MeshScale` | **1.44** | À CALIBRER | `260 / 180` — en jeu : `135 × 259 × 518 uu` |
| `MeshOffsetZ` | **−259** | À CALIBRER | `−CapsuleHalfHeight` : les pieds au bas de la capsule, comme le Grunt |
| `CapsuleHalfHeight` | **259** | À CALIBRER | la capsule fait 518, elle couvre toute la silhouette |
| `CapsuleRadius` | **95** | **À CALIBRER** | couvre le **torse, les hanches et les bottes** (≈178 de large en jeu). **Les épaulières (259) et les poings (250) débordent volontairement** : une capsule à 130 rendrait le Tank plus large que son corps visible et donnerait un mur invisible. Si les tirs semblent passer à travers ses épaules, **c'est ce chiffre qu'on monte** |
| `HeadHitboxRadius` | **86** | À CALIBRER | valeur **locale** identique au Grunt : l'os `head` est le même. Effet en monde ×1.44 |
| `HeadHitboxHeight` | **316** | À CALIBRER | idem. Rappel `§13` : sur le Tank le headshot **n'est pas létal**, il vaut ×3 |

**Point faible dorsal** (`WeakPointHitbox`, `SPEC_ENEMIES §4`/`§6`) — le cœur `OD_Amber_Heat` est
modélisé et **mesuré sur le mesh** : centre `(−41 · 0 · 278)` en espace mesh, rayon englobant `15,8`.
En jeu (×1.44) : à **`400 uu` du sol**, dans le dos, **rayon `22,8`**.

✅ **Le socket `back` existe depuis le 2026-08-21**, posé sur **`spine_05`** à la position locale
**`(0 · 4 · −41)`** — dérivée de la matrice de repos de l'os dans Blender, pas estimée.
Il est porté par **`SK_Enemy_Tank`**, pas par le squelette : seul le Tank a un point faible, et le
mettre sur `SKEL_Enemy_Humanoid` l'aurait donné aussi au Grunt et au Shooter.

| Clé | Valeur | Statut |
|---|---|---|
| `WeakPointHitboxRadius` | **16** (local, ×1.44 → **23** en monde) | À CALIBRER — couvre le cœur, pas le dos entier |
| Socket parent | `spine_05` | ✅ posé |

⚠️ **Une vérification d'œil reste à faire** : ouvrir `SK_Enemy_Tank`, afficher les sockets, et
confirmer que `back` tombe **sur l'octogone ambre**. La position est dérivée d'une mesure Blender et
suppose que le FBX a préservé les axes d'os à l'import — c'est la seule hypothèse de la chaîne, et
elle se tranche en un regard. Si le socket est ailleurs, c'est cette hypothèse qui est fausse, pas
le chiffre.

### Projectile Shooter

| Clé | Valeur | Statut |
|---|---|---|
| `Projectile_Speed` | 2200 uu/s | À CALIBRER |
| `Projectile_Radius` | 25 uu | À CALIBRER |
| `Projectile_LifeTime` | 5 s | À CALIBRER |
| `Projectile_Homing` | 0 | À CALIBRER — **pas de homing dans le MVP** |

| `Projectile_LeadFactor` | 0 | À CALIBRER — **pas d'anticipation de tir au MVP** |

Le projectile doit être **visible et évitable** à 3000 uu/s de vitesse joueur. C'est le critère
de validation, pas le chiffre.

### Comportement & budget IA

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `EnemyScan_Rate` | 0.2 | s | À CALIBRER | scan de distance centralisé dans `BP_LevelManager`. **Les 4 clés de ce bloc vivent sur `BP_LevelManager`**, `Instance Editable` catégorie `Tuning` (2ᵉ voie de **R3**) — il n'y a pas de `PDA_LevelData` avant le J15. Défauts posés **sur le CDO avant tout placement**, et relus **sur l'acteur posé** dans le sandbox : `12_PIEGES §5.75` évité par construction |
| `EnemyScan_Hysteresis` | 400 | uu | À CALIBRER | marge ajoutée au seuil de désactivation pour éviter le clignotement actif/inactif en bordure |
| `MaxLOSTracesPerScan` | 6 | — | À CALIBRER | budget de traces de ligne de vue par passe de scan, réparti en round-robin |
| `DeactivateBehindDistance` | 6000 | uu | À CALIBRER | au-delà et **derrière** le joueur, l'ennemi est désactivé (`BP_EnemyActivationVolume`) |
| `Enemy_MaxEngagedSimultaneous` | 8 | — | À CALIBRER | budget CPU IA |
| `Grunt_ChargeWindup` | **0.32** | s | À CALIBRER | télégraphe de la charge. **0.5 → 0.32 au J13** : *« beaucoup trop simple à esquiver »* |
| `Grunt_ChargeSpeed` | **2800** | uu/s | À CALIBRER | *(neuf au J13)* vitesse de la charge. Avec `Grunt_ChargeDuration` elle parcourt **980 uu** pour un déclenchement à **700** — elle **dépasse le joueur de 280 uu**, ce qui rend l'esquive latérale payante sans la rendre gratuite |
| `Grunt_ChargeDuration` | **0.35** | s | À CALIBRER | *(neuf au J13)* durée pendant laquelle la charge pousse. Au-delà, `Recover` |
| `Enemy_AttackRecoverTime` | Grunt **0.45** · Shooter **0.25** · Tank 0.8 | s | À CALIBRER | *(neuf au J13)* temps mort après l'attaque. C'est **la fenêtre de punition** : c'est là qu'on tue un Grunt qui vient de rater sa charge. Raccourcie au J13 en même temps que le reste |
| `AimLeadFactor` | Grunt **0.45** · Shooter **0.85** | — | À CALIBRER | *(neuf au J13)* **prédiction de mouvement.** Vise `PosJoueur + VitesseJoueur × facteur × tempsDeVol`. **`0` = tir sur la position courante**, ce que prescrivait `SPEC_ENEMIES §5` avant que Louis ne le renverse au playtest. C'est **le** curseur de difficulté d'esquive : au-dessus de ~1.0 l'ennemi sur-anticipe et devient paradoxalement plus facile |

> **Retune de réactivité du J13**, après playtest : *« beaucoup trop simple à esquiver pour les deux,
> ils ne sont pas assez réactifs au vu de la speed qu'on va avoir. »*
>
> | Clé | Grunt | Shooter |
> |---|---|---|
> | `MoveSpeed` | 550 → **700** | 350 *(ne se déplace plus, cf. ci-dessous)* |
> | `AttackRange` | 200 → 650 → **700** | **4000** |
> | Windup | 0.4 → 0.5 → **0.32** | 0.5 → **0.30** |
> | `AttackCooldown` | 1.5 → **0.9** | 2.2 → **1.1** |
> | `Projectile_Speed` | — | 2200 → **5000** |
>
> **Le Shooter ne s'approche plus** : `UpdateAI` ne déplace l'ennemi que si `dist > AttackRange`.
> Avec 4000 uu de portée il tire de loin, ce qui est son fantasme (`SPEC_ENEMIES §5`, la mine spatiale).
> Le Grunt est inchangé par cette garde — il attaque de toute façon dès qu'il entre en portée.
>
> ⚠️ **Fenêtre d'esquive du Shooter** : `4000 / 5000 − 0.30 = 0.50 s`. C'est **au-dessus** du seuil
> de `SPEC_ENEMIES §5` (`≥ 0.35 s`), mais la prédiction rend l'esquive **directionnelle** — courir
> tout droit ne suffit plus, il faut casser sa ligne. Si ça devient injuste, **baisser
> `AimLeadFactor` avant de toucher à `Projectile_Speed`**.
| `Grunt_RepathRate` | 0.4 | s | À CALIBRER | ⚠️ **sans code au J13** : le sandbox n'a **aucun NavMesh** (mesuré — `find_actors` ne rend qu'`AbstractNavData-Default`), donc `MoveToActor` ne ferait rien, en silence (`§6.24`). Le Grunt chasse **en ligne droite** ; la clé reprend son sens quand le NavMesh arrivera avec le level design (J15) |
| `Shooter_TelegraphTime` | 0.5 | s | À CALIBRER | pré-tir visible |
| `Shooter_TurnRate` | 180 | °/s | À CALIBRER | vitesse de rotation vers le joueur — assez lente pour qu'un strafe rapide la prenne à défaut |
| `Tank_WindupTime` | 0.8 | s | ⛔ **PÉRIMÉE** | remplacée par `attackWindupTime = 1.2` sur `DA_Enemy_Tank` (playtest 2026-08-24). La ligne reste pour l'historique |
| `Tank_ShockwaveForwardOffset` | **250** | uu | ⚠️ À CALIBRER | *(neuve, J17quinquies — retour de playtest : « il tape pas devant lui mais sur lui »)* distance **devant** le Tank où se pose l'épicentre du slam. **Vit sur `BP_EnemyBase` en `Instance Editable`, catégorie `Combat`** (`ShockwaveForwardOffset`) — pas sur le DataAsset, parce que `12_PIEGES §5.161` interdit de créer par outil le getter d'une clé de `PDA_*`. Consommée par `BP_EnemyBase.SpawnTankShockwave`, **sous la garde `ArchetypeIndex == 2`** : Grunt et Shooter ne la lisent jamais. L'épicentre est **figé au spawn** (entrée en `Windup`) et ne suit pas le Tank : la zone est décidée à l'avance, donc esquivable |
| `Tank_ShockwaveMaxRadius` | **950** | uu | ⚠️ À CALIBRER | *(neuve, J17quater ; `400 → 550` le 2026-08-24 — « une bien plus grosse onde de choc »)* rayon final de l'onde de choc du slam. **Vit sur `BP_TankShockwave` en `Instance Editable`, catégorie `Combat`** — pas dans le DataAsset : c'est une propriété de l'onde, pas de l'ennemi. **La même variable pilote le rayon de dégâts (`TryHitPlayer`) ET l'échelle de l'anneau de télégraphe (`EventBeginPlay`, `MaxRadius / 50`)** : les deux ne peuvent pas diverger. ⚠️ **La règle « MaxRadius = AttackRange » du J17quater est PÉRIMÉE** — depuis que l'épicentre part devant, la portée de frappe est `ForwardOffset + MaxRadius` (cf. `Tank_AttackRange`) |
| `Tank_ShockwaveExpandTime` | **0.35** | s | ⚠️ À CALIBRER | *(neuve, J17quater)* temps que met le front à passer de `0` à `MaxRadius`, **après** la fin du windup. ⚠️ **Vitesse du front = `950 / 0.35` = 2714 uu/s — c'est désormais PLUS RAPIDE que le sprint du joueur (1900–2300 uu/s constatés).** Depuis le passage de `MaxRadius` à 950 (J17sexies), **on ne peut plus distancer le front une fois qu'il est parti** : l'esquive se fait pendant les **1,2 s de télégraphe**, en sortant de l'anneau, plus en fuyant l'onde. C'est jouable — sortir de 1200 uu en 1,2 s demande 1000 uu/s, largement sous le sprint — mais **c'est un changement de nature de l'esquive, à valider manette en main**. Curseur pour revenir à une onde fuyable : `ExpandTime` à **0.50** (front à 1900 uu/s). Calé **sous** `attackDuration` (0.467) pour que l'onde ait fini de s'étendre avant que le Tank ne sorte de son état `Attack` |
| `Tank_AttackRange` | **700** | uu | ⚠️ À CALIBRER | `DA_Enemy_Tank.attackRange`, `150 → 400` puis **`400 → 700`** le 2026-08-24 (*« recule encore un peu plus le Tank quand il attaque, il a des grands bras »*). **Contrôle de cohérence à refaire à chaque changement de l'une des trois valeurs** : portée de frappe maximale = `ForwardOffset + MaxRadius` = `250 + 550` = **800 uu**, donc `AttackRange = 700 < 800` — le Tank arme toujours dans une zone où il peut effectivement toucher, avec **100 uu de marge**. Côté contact, l'onde couvre aussi `550 − 250` = **300 uu derrière l'épicentre**, c'est-à-dire 300 uu derrière le Tank : il n'est pas inoffensif au corps-à-corps. ⚠️ **Conséquence de comportement à juger manette en main** : `BP_EnemyBase.UpdateAI` coupe l'`AddMovementInput` dès que le joueur est **dans** `AttackRange` — le Tank se **fige donc à 700 uu (7 m)** et n'entre plus au corps-à-corps. `acceptanceRadius` (140) **n'est lu nulle part dans `BP_EnemyBase`** (vérifié graphe par graphe le 2026-08-24) : ce n'est pas lui qui gouverne l'approche |
| `Tank_ShockwaveLaunchHorizontal` | **1200** | uu/s | ⚠️ À CALIBRER | *(neuve, J17quater ; `0 → 1200` le 2026-08-24 — « une explosion en son centre qui propulse le joueur »)* projection **radiale** du joueur au passage de l'onde. Direction = `Normalize(PlayerLocation − Epicentre)` **avec Z forcé à 0** : le joueur part en s'éloignant du centre, sur la ligne épicentre→joueur. **Repli explicite** si le joueur est pile sur l'épicentre (`longueur XY ≤ 1 uu`) : le `ForwardVector` de l'onde, qui vaut le `ForwardVector` du Tank au moment du spawn. Appliquée dans `ApplyShockwaveHit`, **sous la même garde `bHasHit`** que les dégâts : une seule projection par slam |
| `Tank_ShockwaveLaunchVertical` | **500** | uu/s | ⚠️ À CALIBRER | *(neuve, J17quater ; `0 → 500` le 2026-08-24)* composante verticale du même levier. `LaunchCharacter` est appelé avec **`bXYOverride = true` et `bZOverride = true`** : l'impulsion **remplace** la vélocité du joueur, elle ne s'y ajoute pas — sinon un joueur lancé à 2000 uu/s ne sentirait rien |
| `HitFlash_Duration` | 0.08 | s | **INACTIVE** | flash blanc à l'encaissement. `M_Toon_Enemy` existe depuis le J12 mais **n'expose pas** `HitFlash` : une clé qui ne pilote rien est le piège `12_PIEGES §6.24`, le paramètre se posera avec le code qui l'anime (J14) |
| `Death_RagdollDuration` | **1.5** | s | **VALIDÉ** | **`D67`** — durée du ragdoll avant le dissolve. **Rallumée le 2026-08-21 (J12bis)** après réparation de l'échelle. **`0` coupe toute simulation physique** dans `Die()` : ce n'est pas une durée nulle, c'est un `Branch` — aucun `SetSimulatePhysics`, aucun changement de profil de collision, le dissolve enchaîne directement. C'est la sortie de secours de `D67`, et elle a servi le jour même de son écriture (cf. l'encadré) |
| `Death_DissolveDuration` | 0.5 | s | À CALIBRER | durée du fondu de disparition, **après** le ragdoll. Mort totale = `Death_RagdollDuration + Death_DissolveDuration` = **2.0 s** |
| `Death_ImpulseFromDamage` | **900** | uu/s | **VALIDÉ** | Vitesse ajoutée au cadavre **au moment de la mort**, dans la direction du tir (`-HitNormal` de `S_DamageInfo`). Posée le 2026-08-21 sur demande de Louis : *« un petit impulse pour qu'il parte un peu en arrière quand on le tue au pistolet laser »*, montée de 400 à **900** au playtest suivant (*« tu peux en rajouter un peu plus »*). **C'est une vitesse, pas une impulsion au sens physique** — elle ne dépend pas de la masse, donc elle est prévisible. `0` la désactive. Consommée par `BP_EnemyBase.ApplyDeathImpulse`, appelée par `Die()` sous la même garde `Death_RagdollDuration > 0`. **Pas de test du type de dégât : l'effet se sélectionne tout seul** — sur un kill melee, `DeathVelocity` vaut déjà plusieurs milliers d'uu/s et 400 est négligeable ; sur un kill laser, `DeathVelocity ≈ 0` et 400 domine. |

#### Limites angulaires du ragdoll — `PHYS_Enemy_Grunt` (J12bis)

Posées le 2026-08-21 après le premier essai : le corps s'effondrait **d'un bloc en tas de membres**.
Deux causes mesurées — les 18 contraintes étaient à `Limited/45°` **sur les trois axes** (45° de flexion
latérale et de torsion sur un coude, c'est ce qui rend les membres difformes), et **les 2 épaules
`upperarm_l/r ← spine_05` étaient en `Free`**, sans aucune limite : ce sont celles rebranchées au J12
après retrait des clavicules, elles n'en avaient jamais reçu.

| Articulation | Swing 1 | Swing 2 | Twist | Statut |
|---|---|---|---|---|
| `spine_01..05` | 10° | 10° | 8° | À CALIBRER |
| `neck_01`, `neck_02` | 15° | 15° | 10° | À CALIBRER |
| `head` | 12° | 12° | 8° | À CALIBRER |
| `upperarm_*` (épaule) | 50° | 50° | 20° | À CALIBRER |
| `lowerarm_*` (coude) | 25° | 25° | 8° | À CALIBRER |
| `hand_*` (poignet) | 15° | 15° | 10° | À CALIBRER |
| `thigh_*` (hanche) | 40° | 40° | 15° | À CALIBRER |
| `calf_*` (genou) | 25° | 25° | 8° | À CALIBRER |
| `foot_*` (cheville) | 15° | 15° | 10° | À CALIBRER |

> **Le sens des curseurs.** Le Grunt est un robot en plaques rigides : des limites **serrées** sont
> plus justes qu'un ragdoll humain. Si c'est encore trop mou, baisser d'abord **`spine` et l'épaule** ;
> si c'est trop raide et qu'il tombe comme une planche, monter **`coude` et `genou`**.
> Toutes les contraintes sont en `Limited` sur les trois axes — **aucune en `Free`, aucune en `Locked`** :
> verrouiller un axe demanderait de connaître l'orientation du repère de chaque contrainte, qui n'est
> pas exposée par l'outillage. C'est un premier réglage à juger en jeu, pas une vérité anatomique.
| `Placement_MinReactionTime` | 0.6 | s | À CALIBRER | temps de réaction mini garanti au joueur (règle de LD) |

### Knockback reçu & wall slam (côté ennemi — `BPC_KnockbackReceiver`)

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `Knockback_MinImpulse` | 800 | uu/s | À CALIBRER | sous ce seuil, l'ennemi est bousculé mais n'entre pas dans l'état « en vol » slammable — **c'est cette clé qui garde le décollage, pas `WallSlam_MinImpactSpeed` (`D60`)** |
| `Knockback_AirDrag` | **0.6** | /s | **VALIDÉ** | **`D61`** puis **`D65`** — frottement latéral pendant le vol (`CMC.FallingLateralFriction`), décroissance exponentielle `v(t) = v₀·e^(−k·t)`. ⚠️ **Cette clé ne se règle pas seule : elle se règle CONTRE le temps de vol.** Constante de temps horizontale = `1/k`. Si `1/k ≪ t_air`, l'horizontale meurt avant la fin du vol et la trajectoire cesse d'être une parabole — l'ennemi s'arrête en X, finit de monter, puis **retombe à la verticale**. C'est ce qui s'est passé à `2.5` (`1/k = 0.4 s` contre `t_air = 1.6 s`). **Règle : viser `1/k ≥ t_air`**, ici `1/0.6 = 1.67 s ≥ 1.22 s`. |
| `WallSlam_MaxNormalZ` | 0.4 | — | À CALIBRER | `abs(Hit.Normal.Z)` au-dessus de cette valeur = sol ou plafond → aucun dégât de slam |

Les dégâts eux-mêmes restent en §12 (`WallSlam_Damage`, `WallSlam_DamagePerSpeed`, `WallSlam_MinImpactSpeed`).

> ✅ **LE RAGDOLL EST RALLUMÉ** (`Death_RagdollDuration = 1.5`) depuis le **2026-08-21 (J12bis)** —
> la dette d'échelle de `12_PIEGES §5.78` est **payée**, plus contournée.
>
> Ce qui a été fait : les 7 FBX de `Art_Source/Grunt/` régénérés (le mesh fait **360 uu** nativement,
> `UnitScaleFactor = 1`, aucune échelle sur les os), réimportés en `Reimport With New File`
> (`§5.86`), `Enemy_MeshScale` passé à **1** et `HeadHitbox` doublée pour compenser,
> `PHYS_Enemy_Grunt` mis à l'échelle **×200** sur ses 21 corps — `pelvis r 0.14 → 28`,
> `head 0.10 → 20`, `thigh 0.085 → 17`, 20 contraintes intactes.
> **La cause n'était pas celle écrite ci-dessous** mais un réglage d'export (`§5.80` / `§5.84`).
> Détail complet : `Docs/Journal/2026-08-21_J12bis_Echelle_Grunt.md`.
>
> ⚠️ **Toute valeur de physique de cet ennemi se saisit désormais en uu**, plus en unités d'os.
>
> Le diagnostic du J12, conservé parce qu'il reste la meilleure description du symptôme :
>
> | Mesure | Chiffre | Lecture |
> |---|---|---|
> | Génération des corps | `radius = length = 0.505` sur **les 34 os** | valeur **plancher** : le moteur ne mesure rien en espace d'os |
> | Position du bassin à la mort | `189.65 → 3.40` en 0.15 s | une chute libre ferait **11 uu**. C'est une **translation rigide** |
> | Écart bassin–tête pendant la chute | `135.58` (debout : `135.53`) | la **pose est intacte** : tout le rig descend d'un bloc |
>
> Le bassin atterrit **à l'origine du mesh**, c'est-à-dire aux pieds : le cadavre reste **debout,
> enterré jusqu'à la taille**. Deux échelles non unitaires se cumulent — les os (~100, hérité de
> l'Armature Blender) et le composant (`Enemy_MeshScale = 2`) — et la mise en place des corps par
> le moteur se trompe d'un facteur d'échelle. **Aucun réglage Blueprint ne corrige ça** : le calcul
> est interne au moteur.
>
> **Ce qui a quand même été gagné** : `SetPhysicsTransformUpdateMode(ComponentTransformIsKinematic)`
> a supprimé l'enfoncement continu — le cadavre passait de `−53 et descendait` à `2.2 et stable`.
> Le nœud reste dans `Die()`, sous la garde `Death_RagdollDuration > 0` : il resservira tel quel.
>
> ~~**`PHYS_Enemy_Grunt` reste valide et saisi en unités d'os**~~ (bassin `0.14` = 14 uu, 21 corps,
> 20 contraintes, `bUseCCD`) — ❌ **périmé le lendemain (J12bis).** Il n'a **pas** resservi : mettre
> ses corps à l'échelle ×200 ne met pas à l'échelle les **repères** de ses contraintes, et le
> cadavre se repliait sur un point. Une fois le squelette réparé, la génération automatique
> remarche : l'asset a été **régénéré** sous le nom `PHYS_Enemy_Grunt` (16 corps, valeurs en uu),
> et la version en unités d'os a été **supprimée**.
>
> **Pour rallumer** : réparer le squelette (voir le journal du J12), puis remettre la clé à `1.5`.
> **Rien d'autre n'est à toucher** — `Die()` porte un `Branch`, à `0` aucune ligne de physique ne
> s'exécute.

> **`D67` — les deux clés `Death_*` vivent elles aussi dans `PDA_EnemyData`**, pour la même raison
> que les 6 clés de knockback ci-dessous : un acteur déjà posé fige les défauts de ses composants
> (`12_PIEGES §5.75`), et `10_DEFINITION_OF_DONE §5` exige que les stats d'un ennemi soient dans son
> `DA_Enemy_*`. Bénéfice direct : **le Tank pourra rester au sol plus longtemps que le Grunt** sans
> une ligne de code. Posées le 2026-08-21 sur `DA_Enemy_Grunt` : `1.5` et `0.5`, relues sur l'asset.

> ⚠️ **`D62` — ces 6 clés vivent dans `PDA_EnemyData`, PAS sur `BPC_KnockbackReceiver`.**
> `Knockback_AirDrag` · `Knockback_MinImpulse` · `Knockback_MaxFlightTime` ·
> `WallSlam_MinImpactSpeed` · `WallSlam_Damage` · `WallSlam_DamagePerSpeed` sont des propriétés de
> `PDA_EnemyData` (`08_DATA_SCHEMAS §3`), lues au `BeginPlay` par `BPC_KnockbackReceiver.CacheRefs`.
> Les variables du composant sont des **caches**, non `Instance Editable` : **on ne les règle pas
> dans l'inspecteur, on règle `DA_Enemy_Grunt`.**
>
> **Pourquoi.** Un acteur déjà posé dans un niveau **fige sa copie** des défauts d'un composant au
> moment où on le lui ajoute ; changer le défaut de classe ensuite ne l'atteint plus jamais, et PIE
> clone le monde éditeur. Mesuré au J11 : les 6 Grunts du sandbox lisaient encore `AirDrag = 0` et
> `MinImpactSpeed = 1500` alors que le CDO *et* le template disaient `2.5` et `900`. Détail complet :
> `12_PIEGES §5.75`. C'est aussi ce qu'exigeait déjà `10_DEFINITION_OF_DONE §5` — *« ses stats sont
> dans son `DA_Enemy_*`, pas dans le BP »*.
>
> Corollaire de design, et il est bienvenu : **la traînée devient per-ennemi.** Le Tank (J17) pourra
> freiner plus fort que le Grunt — c'est exactement « grand et lourd ».
> `WallSlam_MaxNormalZ` reste sur le composant : c'est une règle de **géométrie**, pas une stat.

### Boss

| Clé | Valeur | Clé | Valeur |
|---|---|---|---|
| `Boss_TargetFightDuration` | 90 s | `Boss02_ArenaLength` | 7000 uu |
| `Boss_PhaseTransitionPause` | 0.6 s | `Boss02_DashTelegraph` / `_DashSpeed` | 0.6 s / 5000 uu/s |
| `Boss01_ArenaDiameter` | 4800 uu | `Boss02_SelfStunDuration` | 1.5 s |
| `Boss01_SweepTelegraph` / `_SweepDuration` | 0.9 s / 1.4 s | `Boss02_VolleyTelegraph` | 0.8 s |
| `Boss01_MortarCount` / `_MortarTelegraph` | 4 / 0.7 s | `Boss02_FloorBurnTelegraph` / `_Duration` | 1.2 s / 6.0 s |
| `Boss01_PulseTelegraph` / `_PulseDuration` | 1.1 s / 2.0 s | | |

Toutes `[À CALIBRER]`. `MaxHealth`, `AttackDamage`, `ScoreBase` des boss vivent dans `DA_Boss_01/02`.

> **Dimensions d'arène** : `Boss01_ArenaDiameter` = **4800 uu**, `Boss02_ArenaLength` = **7000 uu**.
> Ces deux valeurs font foi — `Docs/Specs/SPEC_LEVELDESIGN.md` doit s'y aligner, pas l'inverse.
> Justification : à 4800 uu de diamètre, traverser l'arène du Boss 01 à `Speed_SprintCap` prend ~3,2 s,
> soit plus que `Boss01_SweepTelegraph + _SweepDuration` — l'esquive reste possible sans être gratuite.
> Le couloir du Boss 02 (7000 uu) laisse ~1,4 s de réaction face au dash à 5000 uu/s.

---

## 14. Score & Rank

### Formule (v1, à calibrer)

```
Score = ( ScoreKills + ScoreSpeed + ScoreTime ) × StyleMultiplier

ScoreKills  = Σ ScoreBase(ennemi)  [+ 50 % si headshot, + 30 % si wall slam]
ScoreSpeed  = round( AvgSpeed / 10 ) × 5
ScoreTime   = max( 0, (ParTime - Time) × 100 )
```

| Clé | Valeur | Statut |
|---|---|---|
| `Style_Max` | 5.0 | À CALIBRER |
| `Style_Start` | 1.0 | À CALIBRER |
| `Style_DecayPerSec` | 0.25 | À CALIBRER |
| `Style_DecayDelay` | 2.0 s | À CALIBRER |
| `Style_Gain_Kill` | +0.15 | À CALIBRER |
| `Style_Gain_Headshot` | +0.35 | À CALIBRER |
| `Style_Gain_MeleeKill` | +0.30 | À CALIBRER |
| `Style_Gain_WallSlamKill` | +0.50 | À CALIBRER |
| `Style_Gain_WallRide` (par seconde) | +0.20 | À CALIBRER |
| `Style_Gain_Dash` | +0.05 | À CALIBRER |
| `Style_Gain_SlideKill` | +0.25 | À CALIBRER |
| `Style_Gain_AirKill` | +0.30 | À CALIBRER |
| `Style_Gain_HighSpeedSustain` (>3000 uu/s, /s) | +0.10 | À CALIBRER |
| `Style_Loss_TakeDamage` | −0.75 | À CALIBRER |
| `Style_Loss_Idle` (<500 uu/s pendant 1 s) | −0.50 | À CALIBRER |
| `Style_Loss_Heat` (par seconde, tant que `CurrentHeat >= Heat_WarningThreshold`) | **−0.20** | **[À CALIBRER]** — `D58` |
| `Style_Loss_Death` | reset à 1.0 | À CALIBRER |
| `Style_MinSpeedForDashGain` | 1500 uu/s | À CALIBRER — anti-spam de dash à l'arrêt |
| `Style_DiminishPerRepeat` | 0.7 × | À CALIBRER — même event répété = gain × 0.7 cumulatif |
| `Style_Tier_Thresholds` | 1.5 / 2.5 / 3.5 / 4.5 | À CALIBRER — paliers visuels du HUD |
| `Style_ResetDiminishAfter` | 4.0 s | À CALIBRER — retour au gain plein |

> **`Style_Loss_Heat`** (`11_ARBITRAGES D58`, 2026-08-20) — **la seule conséquence de la chaleur.**
> Perte **continue**, appliquée par le timer `Heat_TickInterval` (`§11`) tant que
> `CurrentHeat >= Heat_WarningThreshold`, jamais un événement ponctuel : la chaleur est un **état**,
> pas un accident. Elle **n'entre pas dans `E_StyleEvent`** et n'est donc soumise ni à la
> dégressivité `Style_DiminishPerRepeat` ni à `Style_ResetDiminishAfter` — même traitement que la
> décroissance de `Style_DecayPerSec`, avec lequel elle se **cumule**.
> ⚠️ **`Heat_CoolSpeedThreshold` (`§11`) et le seuil de `Style_Gain_HighSpeedSustain` sont la même
> valeur, volontairement** : au-dessus de 3000 uu/s le joueur gagne du style **et** refroidit son
> arme. Une seule règle à apprendre. **Changer l'une sans l'autre casse l'intention de D58.**
>
> **Dette datée au J18** : `BPC_StyleMeter` n'existe qu'au J18. Au J9, `BPC_Heat` calcule et
> **affiche** la perte qui s'appliquera (`SPEC_UI_HUD §3.3`) sans que personne ne la consomme.
> C'est la parade au piège « une valeur de tuning qui ne pilote rien » (`12_PIEGES §6.24`).
>
> **Où vit la valeur, au J9** (implémenté le 2026-08-20) : `Style_Loss_Heat` n'a **aucun DataAsset
> hôte** — elle appartient au style, et `PDA_ScoreData` n'existe pas. Elle est donc portée par
> `BPC_Heat.StyleLossHeatPerSecond`, variable **`Instance Editable`, catégorie `Heat|Tuning`**,
> défaut **0.20** (magnitude positive, affichée avec son signe : `STYLE -0.20/s`). C'est la seconde
> forme autorisée par **R3** (« DataAssets **ou** variables `Instance Editable` + `Category` »).
> ⚠️ Le défaut réel se pose sur le **template SCS du composant** dans `BP_LaserWeapon`
> (`…BP_LaserWeapon_C:Heat_GEN_VARIABLE`), **pas** sur le CDO de `BPC_Heat` — cf. `12_PIEGES §5.42`.
> Au J18, la clé déménage dans le DataAsset du style et cette variable disparaît.
>
> **`Style_ResetDiminishAfter`** : délai sans répétition d'un event avant que son gain redevienne plein.
> `Style_DiminishPerRepeat` (0.7 ×) s'applique en cascade tant que le **même** `E_StyleEvent` se répète
> (kill → ×1.0, kill → ×0.7, kill → ×0.49…). Si ce même event n'est pas rejoué pendant
> `Style_ResetDiminishAfter`, son compteur de répétitions repart à zéro et le gain revient à ×1.0.
> Le compteur est **par event**, pas global : enchaîner headshot / wall slam / slide kill ne diminue rien.

### Score — annexes

| Clé | Valeur | Statut |
|---|---|---|
| `Score_DeathPenalty` | −1500 pts | À CALIBRER |
| `Score_SpeedSampleRate` | 10 Hz | À CALIBRER |
| `Score_StyleTickRate` | 10 Hz | À CALIBRER |
| `Kill_HeadshotBonus` | +50 % | À CALIBRER |
| `Kill_WallSlamBonus` | +30 % | À CALIBRER |
| `Results_StepDelay` | 0.35 s | À CALIBRER — cadence d'apparition des lignes |
| `Results_TieTolerance` | 2 % | À CALIBRER — marge sous laquelle une stat n'est pas « la coupable » |
| `Boss_ScoreBase` | 2000 pts | À CALIBRER |
| `Boss_PhaseClearBonus` | +500 pts | À CALIBRER |
| `Boss_NoHitBonus` | +2000 pts | À CALIBRER |
| `Boss_DamagePenaltyPerHit` | −150 pts | À CALIBRER |

### Seuils de rank
Définis **par niveau** dans `DA_Level_*` (cf. `Docs/08_DATA_SCHEMAS.md`), pas globalement.
Méthode : Louis fait un run « propre mais pas parfait » → c'est le seuil **A**.
```
S = ParScore × 1.00     (temps expert, ~100 % kills, style ≥ 4.0)
A = ParScore × 0.80
B = ParScore × 0.60
C = ParScore × 0.40
D = en dessous
```

---

## 15. Loot & upgrades

### Drop rates par coffre

| Coffre | Common | Rare | Epic | Nb de choix |
|---|---|---|---|---|
| D | 100 % | 0 % | 0 % | 1 |
| C | 85 % | 15 % | 0 % | 1 |
| B | 65 % | 35 % | 0 % | 2 |
| A | 40 % | 50 % | 10 % | 2 |
| S | 15 % | 55 % | 30 % | 3 |

Toutes `[À CALIBRER]`. Le joueur choisit **1 upgrade parmi N** propositions.

### Valeurs d'upgrade par rareté

| Upgrade | Common | Rare | Epic |
|---|---|---|---|
| `+MaxHealth` | +15 | +30 | +50 |
| `+LaserDamage` | +8 % | +18 % | +30 % |
| `+MeleeDamage` | +12 % | +25 % | +45 % |
| `+MaxSpeed` (hard cap) | +5 % | +10 % | +18 % |
| `+Acceleration` | +10 % | +20 % | +35 % |
| `+SpeedRetention` | +2 % | +4 % | +7 % |
| `+DashRecharge` (cooldown) | −10 % | −20 % | −33 % |
| `+SlideBoost` | +15 % | +30 % | +50 % |
| `+WallRideDuration` | +20 % | +40 % | +70 % |
| `+HeatCapacity` | +15 % | +30 % | +50 % |
| `+HeatRecovery` | +15 % | +30 % | +55 % |
| `+DashCharges` | — | — | +1 |

Modificateurs de gameplay (Rare/Epic uniquement) : `Dash Recharge on Kill` (−0.25 s/kill),
`Overcharged Laser` (×2 premier tir), `Momentum Core` (+SpeedRetention saut), `Impact` (+50 % knockback),
`Thermal Core` (heat decay ×1.5). Toutes `[À CALIBRER]`.

**Garde-fou (GDD §49)** : cumul maximum d'une même stat = **+100 %** sur une run.

| Clé | Valeur | Statut |
|---|---|---|
| `StatCapUp` | +100 % | À CALIBRER — plafond de cumul à la hausse |
| `StatCapDown` | −60 % | À CALIBRER — plafond de réduction (`DashCooldown`) |
| `Modifier_OverchargedLaser_RechargeWindow` | 0.5 s | À CALIBRER |
| `Loot_ChestOpenDuration` | 1.2 s | À CALIBRER |
| `Loot_CardRevealStagger` | 0.15 s | À CALIBRER |
| `Loot_CardFlyToHUDDuration` | 0.4 s | À CALIBRER |

---

## 16. Caméra & juice

| Clé | Valeur | Unité | Statut |
|---|---|---|---|
| `FOV_Base` | 100 | ° | À CALIBRER (réglable dans Settings 80–120) |
| `FOV_MaxAdditive` | +25 | ° | À CALIBRER |
| `FOV_SpeedForMax` | 4000 | uu/s | À CALIBRER |
| `FOV_InterpSpeed` | 6 | /s | À CALIBRER |
| `FOV_InterpDownScale` | 0.5 | — | **À CALIBRER — ajoutée au J14.** `SPEC_CAMERA_JUICE §2.2` demandait une interp **asymétrique** (« descente : `FOV_InterpSpeed × 0.5` ») sans nommer de clé : la valeur n'était donc écrite nulle part. Multiplicateur appliqué à `FOV_InterpSpeed` **quand le FOV se referme**. À `1.0` l'asymétrie disparaît ; en dessous de `0.3` la fermeture devient si lente qu'elle se lit comme un bug |
| `CameraTilt_Strafe` | 2.5 | ° | À CALIBRER |
| `CameraTilt_InterpSpeed` | 8 | /s | À CALIBRER |
| `CameraRoll_ClampMax` | 15 | ° | À CALIBRER — plafond dur du roulis caméra, toutes sources cumulées (strafe + wall ride) |
| `Shake_LaserFire` | 0.15 | scale | À CALIBRER |
| `Shake_Headshot` | 0.35 | scale | À CALIBRER |
| `Shake_MeleeHit` | 0.5 | scale | À CALIBRER |
| `Shake_TakeDamage` | 0.8 | scale | À CALIBRER |
| `Shake_HardCollision` | 1.0 | scale | À CALIBRER |
| `Shake_WallSlam` | 0.7 | scale | À CALIBRER |
| `HitStop_MinInterval` | 0.25 | s | À CALIBRER — anti-empilement |
| `DamageIndicator_FadeTime` | 1.0 | s | À CALIBRER |
| `SpeedLines_StartSpeed` | **1900** | uu/s | **[À CALIBRER] — recalibrée au J14d** (ancienne valeur : `2500`) — seuil d'apparition des traits. Calé sur le **bas de la croisière réelle** mesurée par Louis (1900–2300). À 2500 l'effet était à **zéro** pendant toute la conduite normale : `12_PIEGES §6.24` — une clé parfaitement écrite qui ne pilote rien |
| `SpeedLines_FullSpeed` | **3000** | uu/s | **[À CALIBRER] — recalibrée au J14d** (ancienne valeur : `5000`) — vitesse d'opacité maximale. 5000 n'était atteint par **aucune** trajectoire : sortie de wall ride et dash plafonnent vers 4000–4500. À 3000, le haut de croisière (2300) donne déjà `PlayerSpeed01 = 0.36` et un pic de dash sature |
| `ChromaticAberration_MaxAtFullSpeed` | 1.5 | — | À CALIBRER |
| `HitStop_Headshot` | 0.05 | s | À CALIBRER |
| `HitStop_TimeDilation` | 0.05 | — | À CALIBRER |
| `HitStop_HeadshotPriority` | 10 | — | **FIXE** — barème de `SPEC_COMBAT §5.4` (`WallSlam = 20`, `Boss = 30`). Pas un curseur |
| `HitmarkerFadeInTime` | 0.03 | s | **`D66`** — durée du fondu **d'entrée** du hitmarker (`WBP_Hitmarker`, cat. `Feedback|Hitmarker`). Le fondu **de sortie** occupe tout le reste de la durée du palier, il n'a donc pas de clé propre. ⚠️ **Sans underscore** (`12_PIEGES §5.71`). Si le fondu ne se voit pas, le curseur n'est pas celui-ci mais `Hitmarker_*Duration` — à 0.12 s (body) il ne reste que 0.09 s de sortie |
| `HeatBarFillSpeed` | 9.0 | /s | **`D66`** — vitesse d'`FInterpTo` du remplissage de la jauge de chaleur (`WBP_HeatBar`). La valeur reçue de `BPC_Heat` devient une **cible** ; `DisplayRatio` la rejoint en douceur et chaque bloc se teinte progressivement (`Lerp(Color_Empty → ActiveColor)`) au lieu de s'allumer d'un coup. Monter = plus sec, descendre = plus mou |
| `HitStopMeleePriority` | 20 | — | **FIXE** — même barème, palier `melee / wall slam`. Ajoutée au J11 sur `PC_Overdrive`, catégorie `Feedback`. ⚠️ **Sans underscore**, volontairement : `12_PIEGES §5.71` — un `_` rend le `type_id` du getter indevinable |
| `Restart_FadeDuration` | 0.15 | s | À CALIBRER — **le restart doit être quasi instantané** |

> **Les 3 clés `HitStop_*` de tir vivent sur `PC_Overdrive`** (catégorie `Feedback|HitStop`), pas sur
> `BPC_HitStop` : le composant est un **service** qui reçoit durée / dilatation / priorité en
> paramètres, il ne connaît aucun événement de jeu. `HitStop_MinInterval` est la seule clé du
> composant lui-même, parce que c'est sa politique de cadence à lui. Le melee du J11 passera
> `Melee_HitStop` (§12) au même service, avec la priorité 20.

### FOV dynamique — `BP_PlayerCameraManager` + `CF_FOVBySpeed` (J14)

`Content/OVERDRIVE/Player/Blueprints/BP_PlayerCameraManager` — parent `PlayerCameraManager`,
**propriétaire unique du FOV** (`D73`, `SPEC_CAMERA_JUICE §2.1`). Branché par
`PC_Overdrive.PlayerCameraManagerClass`.

Les clés du tableau ci-dessus deviennent des variables `Instance Editable` sur ce Blueprint.
⚠️ **Nommées sans underscore**, volontairement (`12_PIEGES §5.71` / `§5.110`) — le nom de la clé
et le nom de la variable ne sont donc pas identiques. Correspondance, une fois pour toutes :

| Clé de tuning | Variable BP | Catégorie | Valeur posée sur le CDO |
|---|---|---|---|
| `FOV_Base` | `PlayerFOV` | `Camera\|FOV` | **100** |
| `FOV_MaxAdditive` | `FOVMaxAdditive` | `Camera\|FOV` | **25** |
| `FOV_InterpSpeed` | `FOVInterpSpeed` | `Camera\|FOV` | **6** |
| `FOV_InterpDownScale` | `FOVInterpDownScale` | `Camera\|FOV` | **0.5** |
| (l'asset courbe) | `FOVBySpeedCurve` | `Camera\|FOV` | `CF_FOVBySpeed` |

> ⚠️ **`PlayerFOV` n'est PAS encore lu depuis `SG_Settings`** (qui n'existe pas, J24).
> `FOV_Base` sert de **valeur par défaut**, comme `SPEC_CAMERA_JUICE §2.1` l'autorise explicitement.
> Le jour où `SG_Settings` arrive, c'est **cette variable** qu'il écrit (dispatcher
> `OnSettingsApplied`) — rien d'autre ne change dans le camera manager.

Deux variables d'état, **non** `Instance Editable`, catégorie `Camera|State` : `SpeedAdditive` et
`DashAdditive`. Elles sont lisibles en PIE et ce sont **les deux seules sondes utiles** si le FOV
se comporte mal (cf. checklist du journal J14).

**`Content/OVERDRIVE/Data/Curves/CF_FOVBySpeed`** — domaine `uu/s` → image `°` additifs.

#### 🖐️ Table à saisir À LA MAIN — recalibrée au J14d (2026-08-23)

| Clé de courbe | Time (`uu/s`) | Value (`°`) | Ancienne table (J14) | Source |
|---|---|---|---|---|
| 1 | **0** | **0** | `0 → 0` (inchangée) | `SPEC_CAMERA_JUICE §2.2` |
| 2 | **1800** | **0** | `1500 → 0` | bas de la **croisière réelle** de Louis (1900–2300) |
| 3 | **3000** | **25** | `4000 → 25` | `FOV_MaxAdditive` atteint à une vitesse **réellement atteinte** |

Tangentes **aplaties** (`Auto` / `Flat`) sur les trois clés : la montée se fait entièrement entre
**1800 et 3000**. Au-delà de 3000 la courbe plafonne (dernière clé) ; le `Clamp(0, FOVMaxAdditive)`
du Blueprint reste la **ceinture de sécurité** — il borne aussi toute erreur de saisie.

**Pourquoi ce déplacement.** Louis, manche en main le 2026-08-23 : *« 3000 uu/s c'est vraiment
beaucoup, en moyenne j'ai l'impression de tourner aux alentours des 1900 2300 »*. L'ancienne table
plaçait le **plein effet** à 4000 uu/s, une vitesse que seuls un dash ou une sortie de wall ride
atteignent. Le FOV ne bougeait donc quasiment pas pendant la conduite normale, et n'atteignait
jamais son maximum. Gain principal, en tangentes aplaties (≈ `smoothstep`) :

| `HSpeed` | Ancienne table (1500→4000) | **Nouvelle table (1800→3000)** |
|---|---|---|
| 1900 | 1.7° | 0.5° |
| 2100 | 3.6° | 3.9° |
| 2300 | 6.0° | **9.4°** |
| 3000 | 16.2° | **25° (plein)** |
| 4000 (dash) | 25° | 25° (plafond) |

Autrement dit : **la croisière basse reste calme** (le FOV ne « respire » pas pour rien), le haut de
croisière gagne +56 %, et **un pic à 3000 donne enfin le plein effet** au lieu des deux tiers.

> 💀 **Ces trois clés sont saisies à la MAIN par Louis.** Aucun outil MCP ne crée un `CurveFloat`
> ni n'écrit ses clés : la propriété `FloatCurve` de `UCurveFloat` n'est pas exposée à la réflexion
> (`12_PIEGES §5.114`). **Aucune tentative d'écriture n'a été faite au J14d** — la consigne était
> explicite. Corollaire : **je ne peux pas non plus RELIRE la courbe**, donc je ne peux pas certifier
> quelles clés elle porte aujourd'hui. Si le FOV ne suit pas la table ci-dessus après saisie, la
> première hypothèse reste les **clés résiduelles de `ContentIntroCurve`** (l'asset est né d'une
> duplication) — signature : un additif **non nul à vitesse nulle** (0.59° mesuré le 2026-08-22).

### Forme de l'asset `CS_TakeDamage` (J14)

> ⚠️ **Contradiction de doc signalée, pas contournée.** L'en-tête de `SPEC_CAMERA_JUICE` affirme que
> « toutes les valeurs numériques renvoient à `07_TUNING §16` par nom de clé », mais son **§5** porte
> lui-même un tableau chiffré d'amplitudes. Les deux sources existaient donc en parallèle.
> **Arbitrage retenu au J14** : le tableau de `SPEC_CAMERA_JUICE §5` reste la *source d'intention*
> (la « forme » du shake), et **les clés ci-dessous sont la source de vérité de l'asset réellement
> créé**. Elles sont écrites sur le CDO de `CS_TakeDamage`, pas dans un graphe. Toute modification
> se fait ici **et** dans `SPEC_CAMERA_JUICE §5`.

`Content/OVERDRIVE/Player/Blueprints/Shakes/CS_TakeDamage` — parent `LegacyCameraShake`.
L'asset définit la **forme**, `Shake_TakeDamage` (0.8, ci-dessus) définit l'**intensité** au moment du
`StartCameraShake(Class, Scale)`.

| Clé (propriété du CDO) | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `oscillationDuration` | 0.30 | s | **À CALIBRER** | `SPEC_CAMERA_JUICE §5` |
| `oscillationBlendOutTime` | 0.18 | s | **À CALIBRER** | `SPEC_CAMERA_JUICE §5` |
| `oscillationBlendInTime` | **0.0** | s | **À CALIBRER** | ⚠️ **Absente de la spec — décidée au J14.** Un dégât est un événement *subi* : il doit frapper à pleine amplitude à la frame 0. Un blend-in non nul transformerait le coup en « montée », ce qui se lit comme une secousse d'ambiance, pas comme un impact. |
| `rotOscillation.pitch` | amp **1.6** / freq **12** | ° / Hz | **À CALIBRER** | `SPEC_CAMERA_JUICE §5` |
| `rotOscillation.yaw` | amp **1.2** / freq **10** | ° / Hz | **À CALIBRER** | id. |
| `rotOscillation.roll` | amp **1.0** / freq **8** | ° / Hz | **À CALIBRER** | id. |
| `locOscillation.x` | amp **4** / freq **12** | uu / Hz | **À CALIBRER** | Amplitude de `§5`. ⚠️ **Les fréquences de translation sont absentes de la spec — décidées au J14** : recopiées sur les fréquences de rotation du même rang (X↔Pitch, Y↔Yaw, Z↔Roll) pour que translation et rotation battent en phase. Des fréquences désynchronisées donnent une bouillie, pas un impact. |
| `locOscillation.y` | amp **4** / freq **10** | uu / Hz | **À CALIBRER** | id. |
| `locOscillation.z` | amp **3** / freq **8** | uu / Hz | **À CALIBRER** | id. |
| `fOVOscillation` | amp **0** / freq **0** | — | **FIXE** | **Le shake ne touche JAMAIS au FOV** : `SPEC_CAMERA_JUICE §2.1` impose qu'un seul endroit écrive le FOV. Posé explicitement à 0 pour que ce soit une décision lisible et pas un défaut. |
| `waveform` (tous les oscillateurs) | `PerlinNoise` | — | **FIXE** | `SPEC_CAMERA_JUICE §5` : Perlin, « moins mécanique » qu'un sinus. |
| `initialOffset` (tous) | `EOO_OffsetRandom` | — | **À CALIBRER** | Défaut moteur conservé : deux coups consécutifs ne produisent pas la même secousse. |
| `bSingleInstance` | **`true`** | — | **À CALIBRER** | ⚠️ **Décidé au J14, en remplacement provisoire d'une règle de spec non implémentable aujourd'hui.** `SPEC_CAMERA_JUICE §5` confie l'anti-cumul à `BP_PlayerCameraManager` (variable `ActiveShake_Damage` + `StopCameraShake`) — **ce Blueprint n'existe pas encore** (planifié au J14, ligne « camera tilt / shakes »). `bSingleInstance = true` obtient exactement le comportement voulu pour la catégorie `Damage`, qui ne compte qu'un seul shake : un second dégât **redémarre** la secousse au lieu de l'empiler. **À retirer** le jour où le camera manager prend le relais, sinon deux mécanismes d'anti-cumul cohabiteront. |
| `PlaySpace` (pin du nœud) | `CameraLocal` | — | **À CALIBRER** | Défaut du nœud, conservé : la secousse est relative à la vue, donc identique quel que soit le cap du joueur. |

### Flash écran de dégât — `WBP_DamageFlash` (J14)

> ⚠️ **Déviation de `SPEC_CAMERA_JUICE §9` assumée et documentée** : la spec décrit un post-process en
> blend `Multiply`. Le J14 livre un **widget UMG plein écran** — cf. l'encadré ajouté dans
> `SPEC_CAMERA_JUICE §9`. Le fondu est piloté par le `Tick` du widget, patron **`D66`** déjà retenu
> pour `WBP_Hitmarker`.

Variables `Instance Editable` sur `WBP_DamageFlash`, catégorie `Feedback|DamageFlash`.
⚠️ **Nommées sans underscore**, volontairement (`12_PIEGES §5.71` / `§5.110`).

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `DamageFlashAlpha` | 0.25 | ratio 0–1 | **À CALIBRER** | `SPEC_CAMERA_JUICE §9`. Opacité **maximale** du voile. C'est le premier curseur à bouger si l'effet est trop discret ou trop agressif. |
| `DamageFlashHoldTime` | 0.08 | s | **À CALIBRER** | `SPEC_CAMERA_JUICE §9`. Palier à pleine opacité. |
| `DamageFlashFadeTime` | 0.15 | s | **À CALIBRER** | `SPEC_CAMERA_JUICE §9`. Fondu de sortie, **linéaire**. Durée totale du flash = `Hold + Fade` = **0.23 s**. |
| `DamageFlashColor` | `(0.577580, 0.012983, 0.027321, 1.0)` | LinearColor | **À CALIBRER** | `OD_Red_Danger` `#C81E2E`, **valeur linéaire** — conversion sRGB→linéaire obligatoire, `12_PIEGES §5.31`. Sa **luminance linéaire est 0.134** : composée en alpha blend, elle **assombrit** tout ce qui est plus clair qu'elle, c'est-à-dire la quasi-totalité d'une ville blanche en plein jour (`SPEC_CAMERA_JUICE §7.1`). Ne jamais l'éclaircir vers le rose : au-dessus de ~0.30 de luminance l'effet cesserait d'assombrir. |
| `DamageFlash_ZOrder` | **−10** | — | **À CALIBRER** | Sur `PC_Overdrive`, catégorie `Feedback`, à côté de `Crosshair_ZOrder` (10) et `Hitmarker_ZOrder` (20). ⚠️ **Négatif volontairement** : le flash doit passer **sous tout le HUD**, pour imiter fidèlement le post-process qu'il remplace — un blendable teinte la scène 3D, jamais les widgets composés par-dessus. Le HUD reste donc parfaitement lisible pendant le flash (priorité n°1 de `SPEC_CAMERA_JUICE §1`). |

Formule appliquée dans le `Tick` du widget (aucune valeur en dur, aucun `select`) :

```
RenderOpacity = DamageFlashAlpha × Clamp( ( (Hold + Fade) − Elapsed ) / Fade , 0 , 1 )
```

Tant que `Elapsed < Hold`, le quotient dépasse 1 et le `Clamp` produit le **palier** ; ensuite il
descend linéairement jusqu'à 0. **Le palier n'est donc pas une branche de code** — c'est le clamp qui
le fabrique, ce qui supprime le `Branch` que la version naïve aurait demandé.

### Audio du joueur — `BPC_PlayerAudio` (J11)

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `Audio_PitchVariance` | 0.05 | — | **À CALIBRER** | Pitch aléatoire ±5 % sur chaque one-shot — la « variation obligatoire » de `SPEC_AUDIO §8.3 r3`. À 0, toutes les répétitions sonnent identiques |
| `Audio_MovementVolume` | 1.0 | — | **À CALIBRER** | Multiplicateur global des sons de mouvement |

> **Il n'y a volontairement PAS de clé de seuil pour l'atterrissage lourd.** `BPC_MovementState`
> tranche déjà lourd/léger et le diffuse dans `OnLandedSpeed(ImpactSpeed, bWasHardImpact)` :
> l'audio consomme ce booléen. Un second seuil ici créerait **deux vérités concurrentes** sur la
> même question — c'est exactement ce que R3 existe pour empêcher.

### Boucles audio et vent — `BPC_PlayerAudio` (J14e)

Toutes `Instance Editable`, catégorie `Audio|Tuning`.
⚠️ **Nommées sans underscore**, volontairement (`12_PIEGES §5.71` / `§5.110`) — contrairement aux
deux clés du J11 ci-dessus, qui gardent le leur. Nom de clé = nom de variable ici.

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `AudioWindStartSpeed` | **1800** | uu/s | **À CALIBRER** | Vitesse à laquelle le vent commence à monter. **Calée sur le bas de la croisière réelle mesurée par Louis (1900–2300)**, exactement comme `SpeedLines_StartSpeed`. ⚠️ La valeur « naturelle » aurait été 2500 (l'ancien seuil des speed lines) : à 2500 le vent **ne s'entendrait jamais monter** pendant la conduite normale — `12_PIEGES §6.24`, une clé parfaitement écrite qui ne pilote rien |
| `AudioWindFullSpeed` | **3000** | uu/s | **À CALIBRER** | Vitesse du vent à plein volume. `Speed_HardCap` (5000) et même 4000 ne sont atteints que par un dash ou une sortie de wall ride : le plein effet y serait un accident, pas une sensation |
| `AudioWindVolumeMin` | 0.05 | ratio | **À CALIBRER** | Volume de la couche basse **à l'arrêt**. `SPEC_AUDIO §5` demande −40 dB ; 0.05 ≈ −26 dB, plus audible. Baisser si le vent « souffle pour rien » quand on marche |
| `AudioWindVolumeMax` | 1.0 | ratio | **À CALIBRER** | Volume de la couche basse à `AudioWindFullSpeed` |
| `AudioWindHighVolumeMax` | 0.6 | ratio | **À CALIBRER** | Volume max de la couche 3–6 kHz (`S_Wind_Loop_02`). Elle suit **`Wind01²`**, pas `Wind01` : elle n'apparaît donc que dans le haut du registre, ce qui est le rôle que `SPEC_AUDIO §4.2` lui donne (« active seulement au-dessus de `SpeedLines_StartSpeed` normalisé »). À `Wind01 = 0.5` elle ne vaut que 25 % de son maximum |
| `AudioLoopFadeIn` | 0.08 | s | **À CALIBRER** | Fondu d'entrée de `S_Slide_Loop` et `S_WallRide_Loop`. Court : un slide dure ~0.6 s, un fondu de 0.3 s mangerait la moitié du son |
| `AudioLoopFadeOut` | 0.15 | s | **À CALIBRER** | Fondu de sortie des deux mêmes. Plus long que l'entrée : une coupure nette de boucle s'entend comme un bug |
| `AudioSlideLoopVolume` | 1.0 | ratio | **À CALIBRER** | Multiplié par `Audio_MovementVolume` |
| `AudioWallRideLoopVolume` | 1.0 | ratio | **À CALIBRER** | idem |

**Formules effectivement câblées dans `UpdateWind(Speed)`** (aucune valeur en dur, aucun opérateur
arithmétique — `12_PIEGES §5.134`) :

```
Wind01   = MapRangeClamped(Speed, AudioWindStartSpeed, AudioWindFullSpeed, 0, 1)
VolBasse = Lerp(0, Lerp(AudioWindVolumeMin, AudioWindVolumeMax, Wind01), Audio_MovementVolume)
VolHaute = Lerp(0, Lerp(0, AudioWindHighVolumeMax, Lerp(0, Wind01, Wind01)), Audio_MovementVolume)
```

`Lerp(0, X, α)` **est** la multiplication `X × α` (`UKismetMathLibrary::Lerp` n'est pas clampé,
tranché par la source au J14d) ; `Lerp(0, Wind01, Wind01)` est donc `Wind01²`.

**Le vent est alimenté par le dispatcher `OnSpeedChanged` de `BPC_MovementState`, pas par un timer
neuf.** Conséquence voulue : **`BPC_MovementState` n'a reçu aucune modification** (même vertu qu'au
J11). `SPEC_AUDIO §5` décrit un `SetFloatParameter` à 20 Hz sur `MS_Wind_Speed` — ce MetaSound
n'existe pas, et `OnSpeedChanged` ne diffuse que si la vitesse a bougé de plus de
`SpeedBroadcastMinDelta` (1 uu/s), ce qui est **strictement mieux** qu'un timer : zéro appel quand
la vitesse est stable, et une résolution meilleure que 20 Hz quand elle change.

| Valeurs de référence de la courbe du vent | `HSpeed` | `Wind01` | couche basse | couche haute |
|---|---|---|---|---|
| arrêt | 0 | 0.00 | 0.050 | 0.000 |
| croisière basse | 1900 | 0.08 | 0.129 | 0.004 |
| croisière haute | 2300 | 0.42 | 0.446 | 0.104 |
| plein effet | 3000 | 1.00 | 1.000 | 0.600 |
| pic de dash | 4000+ | 1.00 (plafond) | 1.000 | 0.600 |

### Recharge du dash — dispatcher `OnDashRecharged` (J14e)

`BPC_Dash` expose un **second dispatcher**, sans paramètre, émis dans `UpdateCharges` **au moment
exact où une charge est rendue**. Il ne porte aucune valeur de tuning : la cadence est déjà celle de
`Dash_Cooldown` (§8). C'est ce que `SPEC_AUDIO §2.1` appelle « fin de `Dash_Cooldown` ».

⚠️ **Le `Branch` qui l'émet est placé AVANT les deux `Set` de `UpdateCharges`, et ce n'est pas un
détail de style** : sa condition est la sortie d'une chaîne de nœuds **purs** qui lisent
`DashCharges` et `ChargeTimer`. Placé après les `Set`, il aurait relu les valeurs **neuves**
(`ChargeTimer` remis à `Dash_Cooldown`), la condition aurait été toujours fausse et le son ne serait
jamais parti — `12_PIEGES §2.3b`, sans une seule erreur de compilation.

### Hitmarker — `WBP_Hitmarker` (J10bis)

Toutes exposées en variables `Instance Editable` sur le widget, catégorie `Feedback|Hitmarker`.
Le hitmarker de base est un **X de 4 traits diagonaux** ; le palier `Kill` le fait **pivoter de 45°**
(il devient une croix `+`) et l'agrandit. **La taille par palier n'est pas une géométrie séparée :
c'est un `RenderScale` posé sur le widget entier**, dont le pivot `(0.5, 0.5)` est le centre de
l'écran — donc l'agrandissement se fait autour du réticule, exactement là où l'œil est déjà fixé.

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `Hitmarker_StrokeLength` | 10.0 | px | **À CALIBRER** | Longueur d'un trait |
| `Hitmarker_StrokeThickness` | 2.0 | px | **À CALIBRER** | Épaisseur d'un trait |
| `Hitmarker_Gap` | 4.0 | px | **À CALIBRER** | Centre → extrémité **intérieure** du trait |
| `Hitmarker_HaloWidth` | 2.0 | px | **À CALIBRER** | Liseré blanc, **sur chaque bord** (`SPEC_UI_HUD §3.9`) |
| `Hitmarker_BodyScale` | 1.0 | — | **À CALIBRER** | → traits de 10 px, la valeur de référence de la spec |
| `Hitmarker_HeadshotScale` | 1.4 | — | **À CALIBRER** | → 14 px |
| `Hitmarker_KillScale` | 1.6 | — | **À CALIBRER** | → 16 px |
| `Hitmarker_BodyDuration` | 0.12 | s | **À CALIBRER** | |
| `Hitmarker_HeadshotDuration` | 0.18 | s | **À CALIBRER** | |
| `Hitmarker_KillDuration` | 0.25 | s | **À CALIBRER** | |
| `Hitmarker_KillAngle` | 45.0 | ° | **À CALIBRER** | Rotation du palier `Kill`. 0 = même X que le body shot |

Couleurs (catégorie `Feedback|Hitmarker|Colors`), **HEX sRGB et valeur linéaire** — mêmes tokens que
`PALETTE.md`, conversion vérifiée au millionième contre `SPEC_UI_HUD §3.1.4` :

| Clé | Token | HEX | Linéaire (R / G / B) |
|---|---|---|---|
| `Hitmarker_BodyColor` | `OD_Navy_Ink` | `#1B1730` | `0.010960 / 0.008568 / 0.029557` |
| `Hitmarker_HeadshotColor` | `OD_Amber_Heat` | `#FFB020` | `1.000000 / 0.434154 / 0.014444` |
| `Hitmarker_KillColor` | `OD_Magenta_Player` | `#E8336E` | `0.806952 / 0.033105 / 0.155926` |
| `Hitmarker_HaloColor` | `OD_White_Pure` | `#FBFCFE` | `0.964686 / 0.973445 / 0.991102` |

### Portage de l'arme (montage PROVISOIRE — J8)

L'arme est portée par un `SpringArmComponent` **`WeaponSpring`**, enfant de `FirstPersonCamera` sur
`BP_PlayerCharacter`, avec `TargetArmLength = 0`, `bDoCollisionTest = false`,
`bUsePawnControlRotation = false`, et le `ChildActorComponent` `ChildActor_Laser` accroché à son
extrémité. Le léger ressort compense l'absence de bras FP animés.

> **C'est un montage provisoire.** Il disparaît dès que `SK_PlayerArms` existe : l'arme sera alors
> attachée au socket **`S_Weapon`** du squelette de bras et le `WeaponSpring` sera supprimé.
> Décision de Louis, J8.

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `Weapon_LagSpeed` | **45** | /s | **À CALIBRER** | `WeaponSpring.CameraLagSpeed`. Plus bas = arme plus « molle ». Provisoire. **18 → 45 au J8** après playtest : « beaucoup trop mou, le pistolet sort de l'écran ». |
| `Weapon_RotationLagSpeed` | **35** | /s | **À CALIBRER** | `WeaponSpring.CameraRotationLagSpeed`. Provisoire. **14 → 35 au J8**, même retour — c'est le lag de **rotation** qui envoyait l'arme hors cadre en tournant la tête, pas celui de position. |
| `Weapon_LagMaxDistance` | 6 | uu | **À CALIBRER** | `WeaponSpring.CameraLagMaxDistance`. **Butée dure** ajoutée au J8 : quelle que soit la raideur, l'arme ne peut plus s'écarter de plus de 6 uu de son ancrage. C'est le filet de sécurité contre « le pistolet sort de l'écran » ; la raideur n'est plus qu'un réglage de confort. |

### Rendu premier plan de l'arme (anti-clipping) — natif UE 5.8

L'arme est rendue dans la passe **First Person** du moteur (`FirstPersonPrimitiveType = FirstPerson`
sur `WeaponMesh`) : elle a son propre champ de vision et une **plage de profondeur compressée**, ce qui
l'empêche de rentrer dans les murs quand on les longe. Aucune bidouille de matériau, aucun second
`SceneCapture`. Demandé par Louis au J8 après playtest.

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `Weapon_FirstPersonFOV` | 70 | ° | **À CALIBRER** | `FirstPersonCamera.FirstPersonFieldOfView`. Indépendant du FOV du monde (100). Plus bas = arme plus grosse à l'écran. |
| `Weapon_FirstPersonScale` | 0.6 | × | **À CALIBRER** | `FirstPersonCamera.FirstPersonScale`. Compression de la plage de profondeur : c'est **elle** qui supprime le clipping. Baisser si l'arme traverse encore un mur. |

> ⚠️ **La collision de l'arme est coupée PAR LE GRAPHE**, pas par une propriété :
> `WeaponMesh.SetCollisionEnabled(NoCollision)` en tête de l'`EventBeginPlay` de `BP_LaserWeapon`.
> **Ne pas « simplifier » en repassant par une propriété du composant** — trois tentatives ont échoué au
> J8 et laissé le pistolet bloquer la capsule du joueur : le `collisionProfileName` est réappliqué à
> l'enregistrement et écrase `collisionEnabled`, et l'acteur en jeu est spawné depuis le
> `ChildActorTemplate`, pas depuis le CDO. Vérifié **en PIE** : `NoCollision | profil Custom`.
> Détail : `12_PIEGES §5.25` et **`§5.26`**.

Cadrage de `ChildActor_Laser` (relative transform, **pas** des valeurs de tuning) :
location `(30, 12, −12)`, **rotation `yaw = −90°`**. Le yaw n'est pas un choix esthétique : le canon de
`SM_Weapon_LaserPistol` est sur **`+Y`** et non `+X` (bounds mesurées : `X 6.1 × Y 30.0 × Z 14.9`,
bouche à `Y = +22.1`). Sans lui, l'arme vise à droite de l'écran. Cf. `12_PIEGES §5.24`.

### Debug du tir (PROVISOIRE — remplacé par `NS_LaserBeam` au J14)

Variables `Instance Editable` catégorie `Debug` sur `BP_LaserWeapon`. Le J8 n'a **aucun** VFX :
la ligne de debug muzzle → point d'impact est le seul retour visuel du tir.

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `LaserDebug_BeamDuration` | 0.35 | s | **À CALIBRER** | `BP_LaserWeapon.DebugBeamDuration`. Durée de **vie du faisceau**, pas de dessin : le faisceau est redessiné à chaque frame pendant ce temps. ⚠️ **Le fondu n'est PAS linéaire : `alpha = sqrt(BeamTimeRemaining / LaserDebug_BeamDuration)`.** L'alpha reste haut sur les deux premiers tiers puis s'effondre — la durée « perçue » est donc plus longue que la valeur brute. Ne pas lire cette clé comme une durée de fondu linéaire. Valait 0.12 au J8 (« encore trop bref », Louis manche en main, J8bis). |
| `LaserDebug_AttachTime` | 0.05 | s | **À CALIBRER** | `BP_LaserWeapon.DebugAttachTime`. **Fenêtre d'accroche au canon.** Tant que `Elapsed = BeamDuration − BeamTimeRemaining < AttachTime`, `BeamStart` est réécrit à `Muzzle.GetWorldLocation()` ; **au-delà, il est figé en espace monde** et plus rien ne le touche. C'est ce décrochage qui supprime la **duplication** de rayons : une fois l'origine figée, tous les redessins se superposent au pixel près. Le petit éventail résiduel pendant la fenêtre est **voulu** — c'est ce qui donne « ça part du canon ». Monter cette valeur = faisceau plus « collé » à l'arme mais duplication plus visible en course rapide ; descendre à 0 = origine figée dès l'émission. |
| `LaserDebug_GlowWidthMult` | 5.0 | ratio | **À CALIBRER** | `BP_LaserWeapon.DebugGlowWidthMult`. Épaisseur du **halo** = `LaserDebug_LineThickness × ce facteur`. |
| `LaserDebug_GlowAlphaMult` | 0.3 | ratio 0–1 | **À CALIBRER** | `BP_LaserWeapon.DebugGlowAlphaMult`. Alpha du **halo** = `alpha du cœur × ce facteur`. |
| `LaserDebug_DrawLifetime` | 0.05 | s | **À CALIBRER** | `BP_LaserWeapon.DebugDrawLifetime`. **Durée de vie d'un segment dessiné** — à ne pas confondre avec `LaserDebug_BeamDuration`, qui est la durée du *faisceau*. Le faisceau étant redessiné chaque frame, il suffit que cette valeur soit **franchement supérieure à une frame**. Elle valait `DeltaSeconds` (~0.017 s) au premier jet et **plus aucun rayon n'était visible** : un segment dont la durée de vie est de l'ordre de la frame peut être expiré par le line batcher avant d'être rendu. Ne jamais la remettre à `DeltaSeconds`, ni à 0 (0 retombe sur 1 s → traînées fantômes, `12_PIEGES §6.18`). |
| `LaserDebug_LineThickness` | 2.0 | px | **À CALIBRER** | `BP_LaserWeapon.DebugLineThickness` |
| `LaserDebug_LineColor` | **`(0.806952, 0.033105, 0.155926, 1.0)`** *(était `(0.910, 0.200, 0.431, 1.0)`)* | LinearColor | **[À CALIBRER] — réalignée au J14f** | `OD_Magenta_Player` `#E8336E`. **Porteur réel : `BP_LaserWeapon.BeamColor`**, poussé dans `NS_LaserBeam.User.BeamColor` à chaque tir. ⚠️ **Valeur changée au J14f** : l'ancienne était le HEX ÷ 255, pas la conversion sRGB→linéaire qu'impose `PALETTE.md §8` — deux vérités concurrentes, interdites par R3. Retour arrière trivial : recoller l'ancienne valeur sur le CDO, le `…_CAT` et le User Param. **Le canal alpha de cette clé est ignoré** : il est recalculé chaque frame à `sqrt(BeamTimeRemaining / LaserDebug_BeamDuration)`. **R/G/B ne bougent jamais** — cœur et halo partagent exactement la même teinte, seul l'alpha les distingue. Ne pas éclaircir le halo vers le blanc : sur un monde `OD_White_Structure` en plein jour il se délaverait (`SPEC_COMBAT §3.2`). |
| ~~`LaserDebug_LineDuration`~~ | ~~0.06~~ | s | **REMPLACÉE** (J8, correctif game feel) | La variable `DebugLineDuration` a été **supprimée** de `BP_LaserWeapon`. Elle dessinait **une** ligne figée en espace monde : à 3000 uu/s le canon s'éloignait pendant que la ligne restait sur place, exactement `SPEC_COMBAT §13` piège 10. Remplacée par `LaserDebug_BeamDuration`. |

> **Comment le faisceau est dessiné (J8bis, 2ᵉ correctif — accroche puis décrochage).**
> `PlayFireFX` n'affiche rien : il **arme** le faisceau — `BeamStart` = `Muzzle.GetWorldLocation()`,
> `BeamEnd` = `Hit.ImpactPoint` (ou `Hit.TraceEnd` si le tir part à vide),
> `BeamTimeRemaining` = `LaserDebug_BeamDuration`. C'est `UpdateBeam(DeltaSeconds)`, appelé depuis
> l'`EventTick`, qui redessine chaque frame **de `BeamStart` vers `BeamEnd`** :
>
> 1. `Elapsed = LaserDebug_BeamDuration − BeamTimeRemaining` ;
> 2. **si `Elapsed < LaserDebug_AttachTime`**, `BeamStart` est réécrit à `Muzzle.GetWorldLocation()`
>    (le faisceau « colle » au canon) — **sinon on n'y touche plus**, l'origine est figée dans le monde ;
> 3. `alpha = sqrt(BeamTimeRemaining / LaserDebug_BeamDuration)` ;
> 4. **halo** : `DrawDebugLine(BeamStart, BeamEnd, alpha × GlowAlphaMult, thickness × GlowWidthMult)` ;
> 5. **cœur** : `DrawDebugLine(BeamStart, BeamEnd, alpha, thickness)` — **dans cet ordre**, le halo
>    d'abord, et avec **exactement le même `BeamStart` / `BeamEnd`** que le cœur ;
> 6. `BeamTimeRemaining -= DeltaSeconds`.
>
> ⚠️ **La duplication de rayons vient de l'origine relue, pas de la durée.** Version J8 : l'origine
> était relue au muzzle **à chaque frame** pendant toute la vie du faisceau. À ~1900 uu/s le canon
> parcourt ~32 uu par frame et chaque segment vit `LaserDebug_DrawLifetime` (≈ 3 frames) : le joueur
> voyait **deux rayons divergents** depuis le point d'impact (rapporté par Louis, manche en main).
> Le décrochage après `LaserDebug_AttachTime` est le correctif : passé la fenêtre, tous les redessins
> se superposent.
>
> ⚠️ **La durée de dessin passée à `Draw Debug Line` est `LaserDebug_DrawLifetime`, jamais 0 ni
> `DeltaSeconds`.** `Duration <= 0` ne veut **pas** dire « une frame » : le moteur retombe sur
> `ULineBatchComponent::DefaultLifeTime`, qui vaut **1.0 s** — soit exactement le bug qu'on corrige,
> en pire. Cf. `12_PIEGES_OUTILLAGE §6.18`.
>
> ⚠️ **Toute clé neuve de cette section doit être écrite sur le `ChildActorTemplate` de
> `BP_PlayerCharacter`, pas seulement sur le CDO de `BP_LaserWeapon`**, sinon elle vaut `0` en jeu.
> Cf. `12_PIEGES_OUTILLAGE §5.27`. Vérifié en PIE au J8bis pour les 3 clés neuves.
>
> **Dérogation de Tick.** `BP_LaserWeapon` tick **uniquement** pour ce faisceau de debug, et cette
> dérogation saute au J14 (`SPEC_COMBAT §2`).

### Debug du tir — côté cible (PROVISOIRE — remplacé par le juice d'impact au J14)

Variables `Instance Editable` catégorie `Debug` sur **`BP_TargetDummy`** (`Dev/Sandbox/`, sandbox only).
Sans ce retour, un tir sur une cible est **totalement muet** tant que `SpawnHitFX` n'existe pas :
`10_DEFINITION_OF_DONE §1` exige un feedback par action. Une **sphère de debug** est dessinée au
`DamageInfo.HitLocation` à chaque impact **non létal** ; la mort, elle, se lit au `DestroyActor`.

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `TargetDebug_HitSphereRadius` | 25 | uu | **À CALIBRER** | `BP_TargetDummy.DebugHitSphereRadius`. Rayon de la sphère d'impact. La cible fait 60 × 60 × 180 : au-delà de ~30 la sphère déborde du volume et devient illisible. |
| `TargetDebug_HitSphereDuration` | 0.25 | s | **À CALIBRER** | `BP_TargetDummy.DebugHitSphereDuration`. ⚠️ **Ne jamais mettre 0** : `Duration <= 0` sur un `Draw Debug *` ne veut pas dire « une frame », le moteur retombe sur `ULineBatchComponent::DefaultLifeTime = 1.0 s` (`12_PIEGES §6.18`). À 5.5 tirs/s (`Laser_FireCooldown` = 0.18), 0.25 s fait coexister ~1.4 sphère : on lit chaque impact sans empiler. |
| `TargetDebug_HitSphereThickness` | 2.0 | px | **À CALIBRER** | `BP_TargetDummy.DebugHitSphereThickness`. Même épaisseur que `LaserDebug_LineThickness`, pour que la sphère se lise comme la fin du rayon. |
| `TargetDebug_HitSphereSegments` | 12 | — | **À CALIBRER** | `BP_TargetDummy.DebugHitSphereSegments`. Tessellation du fil de fer. Exposée pour ne laisser **aucune** valeur sur un défaut de pin (R3). |
| `TargetDebug_HitSphereColor` | **`(0.806952, 0.033105, 0.155926, 1.0)`** *(était `(0.910, 0.200, 0.431, 1.0)`)* | LinearColor | **[À CALIBRER] — réalignée au J14f** | `BP_TargetDummy.DebugHitSphereColor`. `OD_Magenta_Player` `#E8336E` — **la couleur du joueur et de tout ce qu'il projette** (`SPEC_COMBAT §3.2`, `PALETTE.md §3`). Valeur **strictement identique** à `LaserDebug_LineColor` : le rayon et son impact doivent être la même teinte — c'est ce qui a imposé de la changer ici aussi au J14f. ⚠️ Écrite sur le CDO **et sur les 7 dummies placés** dans `L_Sandbox_Movement`, qui portaient chacun leur copie de l'ancienne valeur (`12_PIEGES §5.127`). |

> ⚠️ **Ces 5 clés doivent valoir la même chose sur les 7 instances placées dans `L_Sandbox_Movement`,
> pas seulement sur le CDO.** Une variable ajoutée à une classe qui a déjà des instances dans un niveau
> naît à **`0`** sur ces instances — soit un rayon nul et une durée de 1 s (le piège ci-dessus).
> Vérifié en PIE le 2026-08-20. Cf. `12_PIEGES_OUTILLAGE §5.34`.

### Hitbox de tête de la cible de test — `BP_TargetDummy.HeadHitbox` (J8sept)

`SphereCollision` nommée **`HeadHitbox`**, **Component Tag `Head`**, enfant de `TargetMesh`.
Elle bloque le canal `Weapon` — posé **dans le graphe** au `BeginPlay`
(`SetCollisionResponseToAllChannels(Ignore)` → `SetCollisionResponseToChannel(ECC_GameTraceChannel3, Block)`
→ `SetCollisionEnabled(QueryOnly)`), **jamais par un preset de collision** (`12_PIEGES §5.15` et `§5.26`).

⚠️ **Les deux colonnes ne sont pas la même chose.** `TargetMesh` est la racine et porte l'échelle
`0.6 / 0.6 / 1.8` ; la sphère en hérite. `USphereComponent::GetShapeScale()` renvoie
`GetMinimumAxisScale()` = **0.6** (source moteur, vérifiée), et la `RelativeLocation` est mise à
l'échelle par le parent sur **1.8**. La valeur saisie dans le panneau Détails n'est donc **pas** la
valeur en uu monde. Le viewport, lui, dessine bien la sphère à sa taille **monde** — c'est donc lui
qui fait foi pour un réglage à l'œil.

| Clé | Valeur MONDE (uu) | Valeur SAISIE sur le composant | Statut | Note |
|---|---|---|---|---|
| `TargetHead_Radius` | **50** | `Sphere Radius = 83.333333` (= 50 / 0.6) | **À CALIBRER** | **Doit dépasser la demi-diagonale du corps (42.4 uu pour 60 × 60), pas sa demi-largeur (30).** À 40 uu la tête rentrait dans le cube dès 45° d'incidence et le headshot devenait impossible en approche oblique (`SPEC_COMBAT §5.1`). |
| `TargetHead_LocalZ` | **+75** au-dessus du pivot (soit `Z = 165` monde, cible posée à `Z = 90`) | `Relative Location Z = 41.666667` (= 75 / 1.8) | **À CALIBRER** | Bande de headshot résultante : `Z` monde ≈ **125 → 180** selon l'angle d'approche (+ 35 uu de débordement au-dessus du crâne). Soit le **haut ~30 %** de la silhouette. |

> ⚠️ **Après tout retuning de `HeadHitbox` dans le Blueprint, il faut RE-POSER les cibles du sandbox.**
> Une recompilation ré-instancie les acteurs déjà placés et **fige** sur eux les valeurs de composant
> du moment ; le template ne les rattrape plus jamais. Et `relativeLocation` est **inécrivable** sur un
> composant d'instance (l'écriture est acceptée et sans effet). Cf. `12_PIEGES_OUTILLAGE §5.35`.
> Sans conséquence au J12 : `BP_EnemyBase` sera réglé **avant** d'être posé.

### Échelles de confort (Settings joueur)

Trois multiplicateurs exposés dans les Settings. **Défaut `1.0`, plage `0.0 – 1.0`** : le joueur ne peut
qu'**atténuer**, jamais amplifier au-delà du réglage d'auteur. À `0.0`, l'effet est totalement désactivé.

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `FOVSpeedEffectScale` | 1.0 | ratio 0–1 | À CALIBRER | multiplie `FOV_MaxAdditive` et `Dash_FOVKick` |
| `TiltScale` | 1.0 | ratio 0–1 | À CALIBRER | multiplie `CameraTilt_Strafe`, `WallRide_CameraTilt`, `Slide_CameraTilt` |
| `ShakeScale` | 1.0 | ratio 0–1 | À CALIBRER | multiplie tous les `Shake_*` de cette section |

Ces échelles sont appliquées dans `BP_PlayerCameraManager`, **jamais** dans les assets `CS_*` eux-mêmes.

### `MPC_Global` — valeurs par défaut de la collection (J14)

`Content/OVERDRIVE/Art/Materials/MPC_Global`. Schéma : `08_DATA_SCHEMAS §6` (7 scalaires + 5 vecteurs,
**tous créés**). Ces défauts sont ceux que le monde applique tant qu'aucun Blueprint n'a encore écrit.

| Paramètre | Défaut | Statut | Note |
|---|---|---|---|
| `PlayerSpeed01`, `StyleMultiplier01`, `HeatRatio`, `OverheatActive`, `DamageFlash01`, `DashFlash`, `DamageVignette` | **0** | **FIXE** | Zéro = état de repos. Un défaut non nul afficherait l'effet **avant** la première écriture BP |
| `WorldTint`, `SunColor`, `AmbientColor`, `FogColor` | `(1,1,1,1)` | **FIXE** | Blanc = neutre multiplicatif |
| `SunDirection` | `(0,0,1,0)` | **[À CALIBRER]** | ⚠️ **Décidé au J14, faute de spec.** `08_DATA_SCHEMAS §6` nomme le paramètre sans dire s'il pointe *vers* le soleil ou *dans le sens* de la lumière. Défaut posé = **verticale monde**, soleil au zénith. `BP_LightingRig` (non écrit) tranchera la convention et devra la documenter ici |

### Effets de vitesse — `BPC_MovementState` (J14)

`PlayerSpeed01` est écrit par `BPC_MovementState`, et par personne d'autre (`11_ARBITRAGES D9`).
Les clés deviennent des variables `Instance Editable`, catégorie **`Movement|SpeedFX`**.
⚠️ **Nommées sans underscore**, volontairement (`12_PIEGES §5.71` / `§5.110`).

| Clé de tuning | Variable BP | Valeur | Statut |
|---|---|---|---|
| `SpeedLines_StartSpeed` | `SpeedLinesStartSpeed` | **1900** uu/s (était `2500`) | **[À CALIBRER] — J14d** (table du §16 ci-dessus) |
| `SpeedLines_FullSpeed` | `SpeedLinesFullSpeed` | **3000** uu/s (était `5000`) | **[À CALIBRER] — J14d** (table du §16 ci-dessus) |
| `SpeedFX_PushInterval` | `SpeedFXPushInterval` | **0.05** s | **FIXE — ajoutée au J14.** 20 Hz. `SPEC_VFX §3.1` interdit explicitement un timer `< 0.05 s` mais ne nommait aucune clé : la valeur n'était donc écrite nulle part. Au-dessus de 0.1 s la montée des traits devient saccadée |

> 💀 **Ces trois variables sont écrites DEUX FOIS** : sur le CDO de `BPC_MovementState` **et** sur
> `BP_PlayerCharacter_C:MovementState_GEN_VARIABLE` (`12_PIEGES §5.25` / `§5.27`). Une variable neuve
> naît à **zéro** sur le template du composant ; à `SpeedFXPushInterval = 0` le timer n'aurait jamais
> démarré. Vérifié en PIE le 2026-08-22 **sur l'instance de jeu** : `2500 / 5000 / 0.05`.
>
> ✅ **Recalibrage du J14d relu sur les TROIS porteurs** (2026-08-23) : CDO `1900 / 3000 / 0.05`,
> template SCS `1900 / 3000 / 0.05`, **et instance PIE `1900 / 3000 / 0.05`**. Le passage par PIE
> n'est pas décoratif — c'est la seule lecture qui prouve quoi que ce soit (`12_PIEGES §5.42`).
> ℹ️ **`BP_PlayerCharacter` n'est posé dans AUCUN niveau** (vérifié par `find_actors` : liste vide) :
> il naît du `PlayerStart`. Le quatrième porteur de `§5.75` — l'acteur figé dans la map — **n'existe
> donc pas ici**, contrairement aux 7 ennemis de `L_Sandbox_Movement`.

### `PP_SpeedLines` — paramètres du matériau (J14)

`Content/OVERDRIVE/Art/PostProcess/PP_SpeedLines` — `Material Domain = Post Process`,
`Blendable Location = After Tonemapping`, `Blendable Priority = 50`.
Groupe de paramètres **`01 - Speed Lines`**. Composition : `SceneColor × Lerp(blanc, LineColor, masque)`
— **`Multiply`, jamais `Add`** (`SPEC_CAMERA_JUICE §7.1`).
**79 expressions** depuis la randomisation par trait du J14 (32 avant).

> ✅ **La chaîne ne peut pas éclaircir, c'est arithmétique.** `Lerp(A = blanc pur (1,1,1), B = LineColor
> (0.011 / 0.0086 / 0.0296), Alpha ∈ [0 ; 0.85])` rend un facteur dont **chaque composante est ≤ 1**,
> et ce facteur part dans un `Multiply` avec `SceneColor` puis dans `EmissiveColor`. Le pixel de sortie
> est donc **toujours ≤ au pixel d'entrée** : un trait ne peut jamais être plus clair que ce qu'il
> recouvre. Relu dans l'asset le 2026-08-22.

| Paramètre | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `LineDensity` | **64** | traits | À CALIBRER | Nombre de traits sur le tour complet. `SPEC_VFX §3.2` (`angle × 64`). **Garder un entier** : une valeur fractionnaire crée une couture visible à 180° |
| `LineScrollSpeed` | **2** | cycles/s | À CALIBRER | `SPEC_VFX §3.2` (`Time × 2`). Défilement angulaire des traits |
| `LineSharpness` | **8** | exposant | **[À CALIBRER] — décidé au J14** | Exposant du `pow()` que `SPEC_VFX §3.2` demande sans le chiffrer. Plus haut = traits plus fins et plus espacés ; à `1` on obtient des coins dégradés, pas des traits |
| `CenterRadius` | **0.25** | ratio d'UV | À CALIBRER | `SPEC_CAMERA_JUICE §7.1` : « rayon intérieur vide = 25 % ». **Zone centrale strictement transparente** — la cible n'est jamais masquée |
| `CenterFadeEnd` | **0.40** | ratio d'UV | **[À CALIBRER] — décidé au J14** | Fin du dégradé du masque central (`SmoothStep(CenterRadius, CenterFadeEnd, r)`). La spec exige un centre vide sans dire comment il se raccorde ; une transition dure se lirait comme un anneau |
| `MaxOpacity` | **0.85** | ratio 0–1 | **[À CALIBRER] — décidé au J14** | Plafond d'opacité à `PlayerSpeed01 = 1`. À `1.0` les traits atteignent le navy pur et mangent l'image ; c'est **le premier curseur à baisser** si l'effet est trop agressif |
| `LineColor` | `(0.010960, 0.008568, 0.029557, 1.0)` | LinearColor | À CALIBRER | `OD_Navy_Ink` `#1B1730`, **valeur linéaire** (`12_PIEGES §5.31`). **Jamais blanc** : `SPEC_CAMERA_JUICE §7.1` — sur une ville blanche en plein jour, un effet d'écran assombrit ou n'existe pas |

#### Randomisation par trait (J14, retour de Louis)

> Retour manche en main : *« les lignes font un peu trop propre, elles sont toutes identiques,
> bien droites bien alignées, faudrait un peu de randomisation, qu'on capte que c'est de l'air »*.
> Le motif régulier se lisait comme une géométrie, pas comme de l'air qui file.

Chaque trait porte désormais un **identifiant** — `Floor(angle × LineDensity + Time × LineScrollSpeed)`,
c'est-à-dire l'entier dont `Frac` prenait déjà la partie fractionnaire — et **cinq hash décorrélés**
en sont dérivés : `frac(sin(id × K) × 43758.5453)` avec `K` = `12.9898 / 78.233 / 37.719 / 93.9898 / 11.135`.
L'identifiant voyage avec le trait : **la randomisation ne scintille pas**, elle suit le trait tant qu'il est à l'écran.

| Paramètre | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `LineLengthJitter` | **0.30** | ratio d'UV | **[À CALIBRER] — décidé au J14** | **Le point n°1 du retour** : décale vers l'extérieur le rayon de départ du trait (`SmoothStep.Min` **et** `.Max` du même montant, la largeur du dégradé est préservée). Rayon de départ ∈ `[0.25 ; 0.55]` → longueurs très inégales. **Décalage toujours positif** : aucun trait ne peut entrer sous `CenterRadius`, la zone centrale de `SPEC_CAMERA_JUICE §7.1` reste garantie |
| `LineThicknessJitter` | **0.50** | ratio 0–1 | **[À CALIBRER] — décidé au J14** | Fait varier l'exposant du `pow()` : `LineSharpness × (1 + (hash×2−1) × jitter)`, soit ∈ `[4 ; 12]` par défaut. Exposant haut = aiguille, bas = trait gros. **Garder < 1** : à `1` l'exposant peut atteindre 0 et le trait remplirait tout l'écran. Un `Max(…, 0.25)` borne le cas limite |
| `LineOpacityJitter` | **0.50** | ratio 0–1 | **[À CALIBRER] — décidé au J14** | Atténue le trait de `1 − hash × jitter`, soit ∈ `[0.5 ; 1]` de son opacité. S'applique **avant** `PlayerSpeed01` et `MaxOpacity` : le plafond global reste maître |
| `LineAngleJitter` | **0.60** | cellule | **[À CALIBRER] — décidé au J14** | Décale le trait **à l'intérieur de sa cellule angulaire** (1 cellule = `1/LineDensity` de tour = 5.625° à 64). Casse l'espacement constant → paquets denses et trous. À `1` on obtient une distribution quasi-Poisson |
| `LineBreathAmount` | **0.30** | cellule | **[À CALIBRER] — décidé au J14** | Oscillation de phase **propre à chaque trait**, à `hash × LineScrollSpeed` Hz (0 à 2 Hz par défaut). C'est ce qui fait « respirer » l'effet plutôt que défiler en bloc |

> 💀 **`LineAngleJitter + LineBreathAmount` doit rester `≤ 1`.** Les deux décalages s'additionnent dans
> la même `Frac` : au-delà de 1 le trait franchit la limite de sa cellule et **se téléporte** d'une
> cellule entière (5.625°). C'est pour ça que la respiration est **positive** (`(sin+1)/2`) et non
> centrée : une oscillation centrée passerait sous 0 et provoquerait le même saut. Défauts : `0.9`.
>
> ✅ **Les cinq amplitudes à `0` redonnent EXACTEMENT le rendu d'avant** — c'est le retour arrière de
> Louis. Vérifié numériquement le 2026-08-22 : émulation Python du graphe **relu dans l'asset**,
> 14 400 échantillons (60 × 60 pixels × 4 temps), **écart max = 0.0**. Chaque chaîne est bâtie pour
> être l'identité à zéro : `×0` pour les décalages, `1 + (…)×0 = 1` pour l'exposant, `1 − (…)×0 = 1`
> pour l'opacité.
>
> ⚠️ Le hash perd en qualité sur les très longues sessions (`id` croît avec `Time × LineScrollSpeed`,
> soit ~2/s : après une heure `id ≈ 7000`, encore largement dans la précision flottante). Sans effet
> sur un niveau de 1 à 3 min.

> ⚠️ **Deux constantes internes ne sont PAS des curseurs** et n'ont donc pas de clé : `0.5` (centre de
> l'écran en UV) et `0.15915494` (= `1/2π`, conversion de l'`atan2` en tour normalisé, sans laquelle
> `LineDensity` ne voudrait pas dire « nombre de traits »). Ce sont des identités mathématiques.
>
> ⚠️ **Pas de correction de ratio d'écran.** Les UV de `ScreenPosition` sont en `[0,1]²` : les traits
> sont donc **elliptiques** en 16:9, pas circulaires. Accepté pour la v1 — ce qui se lit, c'est le
> caractère radial et centré. À revoir seulement si Louis le voit.

### Ordre des blendables — barème de `Blendable Priority` (J14)

`SPEC_VFX §3.2` fixe l'ordre d'application des 8 blendables mais ne donne **aucun chiffre**.
Barème posé au J14, **pas de 10** pour pouvoir insérer sans tout renuméroter :

| Rang | Blendable | `blendablePriority` |
|---|---|---|
| 1 | `PP_Posterize` | 10 |
| 2 | `PP_ToonOutline` | 20 |
| 3 | `PP_SpeedWarp` | 30 |
| 4 | `PP_ChromaticAberration` | 40 |
| 5 | **`PP_SpeedLines`** | **50** ✅ posé |
| 6 | `PP_HeatOverlay` | 60 |
| 7 | `PP_DamageFlash` | 70 |
| 8 | `PP_Vignette` | 80 |

> ⚠️ La priorité ne départage que les blendables **au même `Blendable Location`**. L'ordre réel reste
> d'abord commandé par la location (`Before Tonemapping` avant `After Tonemapping`) : le barème
> n'annule pas le tableau de `SPEC_VFX §3.2`, il l'applique.

### Chaleur de l'arme — paramètres de `M_Weapon_Base` (J14, dette J9 soldée)

Groupe **`02 - Emissive`** de `M_Weapon_Base`, à côté d'`EmissiveColor` / `EmissiveIntensity` (`SPEC_ART_DIRECTION §6.4`).
La bande émissive vire `EmissiveColor → HeatColor` sur `MPC_Global.HeatRatio`, puis clignote vers
`OverheatColor` sur `MPC_Global.OverheatActive`.

| Paramètre | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `HeatColor` | `(1.000000, 0.434154, 0.014444, 1.0)` | LinearColor | À CALIBRER | `OD_Amber_Heat` `#FFB020`, **linéaire** (`12_PIEGES §5.31`). `SPEC_ART_DIRECTION §8.2` |
| `OverheatColor` | `(0.577580, 0.012983, 0.027321, 1.0)` | LinearColor | À CALIBRER | `OD_Red_Danger` `#C81E2E`, **linéaire**. Valeur identique à `DamageFlashColor` : c'est la même couleur de palette, pas un copier-coller |
| `OverheatBlinkHz` | **6.0** | Hz | **[À CALIBRER] — décidé au J14** | Fréquence du clignotement en overheat. Aucune spec ne la chiffrait. En dessous de ~3 Hz ça se lit comme une respiration, au-dessus de ~10 Hz ça stroboscope |

> **Aucune montée d'`EmissiveIntensity` avec la chaleur, volontairement.** `SPEC_CAMERA_JUICE §7`
> l'interdit en une phrase : *« le monde étant éclairé, un émissif qui monte se délave au lieu de
> briller »*. Seule la **teinte** bouge. À `HeatRatio = 0` la chaîne est l'identité : le rendu de
> l'arme est **exactement** celui d'avant le J14.
>
> ⚠️ **Ces trois paramètres n'ont d'effet visible que sur `MI_Weapon_Emissive`** (le seul `MI_` à
> `EmissiveIntensity = 8`). Sur les trois autres slots, `EmissiveIntensity = 0` annule toute la chaîne.

### Socle VFX — `M_VFX_Unlit` et ses deux `MI_` (J14b)

`Content/OVERDRIVE/VFX/Materials/` — le master que `SPEC_VFX §7` spécifie depuis la S1 et qui
**n'existait pas**. Sans lui, les 5 systèmes du J14b auraient tourné sur
`/Niagara/DefaultAssets/DefaultSpriteMaterial`, qui est en **`BLEND_Additive`** : donc
**invisible sur une ville blanche en plein jour** (`SPEC_VFX §1.1` et `§7.1`). Vérifié, pas supposé.

`M_VFX_Unlit` : `MD_Surface` · **`BLEND_Translucent`** · `MSM_Unlit` · `TwoSided` ·
`bUsedWithNiagaraSprites / MeshParticles / Ribbons` · 23 expressions. Chaîne construite :

```
d      = Distance(TexCoord0, (0.5, 0.5))
shape  = (1 − SmoothStep(BodyRadius − SoftEdge, BodyRadius, d))
         × SmoothStep(InnerRadius, InnerRadius + SoftEdge, d)      ← le 2ᵉ facteur = mode anneau
core   = 1 − SmoothStep(BodyRadius − OutlineWidth − SoftEdge, BodyRadius − OutlineWidth, d)
rgb    = Lerp(OutlineColor, VertexColor.rgb, core)                 ← contour SOMBRE sur le pourtour
Emissive = rgb × Intensity
Opacity  = shape × VertexColor.A
```

`VertexColor` est la couleur de particule que Niagara écrit : **aucune couleur n'est en dur dans le
matériau**, elle vient toujours du `User.*Color` du système (`SPEC_VFX §9`).

| Paramètre | Groupe | Défaut master | Unité | Statut | Note |
|---|---|---|---|---|---|
| `BodyRadius` | `Shape` | **0.45** | UV | **[À CALIBRER] — décidé au J14b** | Rayon extérieur de la forme, en espace UV du sprite (0.5 = bord) |
| `SoftEdge` | `Shape` | **0.06** | UV | **[À CALIBRER] — décidé au J14b** | Largeur du fondu d'alpha. À 0 le bord devient dur (style masked) |
| `OutlineWidth` | `Shape` | **0.12** | UV | **[À CALIBRER] — décidé au J14b** | Épaisseur de l'anneau `OutlineColor`. ⚠️ `SPEC_VFX §7` : **jamais 0 sans raison écrite** — c'est lui qui rend l'effet lisible devant le ciel |
| `InnerRadius` | `Shape` | **0.0** | UV | **[À CALIBRER] — décidé au J14b** | 0 = disque plein. > 0 = anneau creux |
| `Intensity` | `Color` | **1.0** | × | **[À CALIBRER] — décidé au J14b** | Multiplicateur d'émissif. ⚠️ Le monter **délave** au lieu de faire ressortir (`SPEC_VFX §7.1`) : sur fond clair, augmenter `OutlineWidth` d'abord |
| `OutlineColor` | `Color` | `(0.010960, 0.008568, 0.029557, 1.0)` | LinearColor | **FIXE** | `OD_Navy_Ink` `#1B1730`, **linéaire** (`12_PIEGES §5.31`) |

| `MI_` | `InnerRadius` | `BodyRadius` | `SoftEdge` | `OutlineWidth` | Usage |
|---|---|---|---|---|---|
| `MI_VFX_Ring` | **0.32** | 0.46 | 0.05 | 0.06 | anneaux (impact, headshot, mort, dash) |
| `MI_VFX_Shard` | 0.0 | 0.44 | 0.04 | **0.14** | éclats — contour épaissi, ils sont petits |
| *(master direct)* | 0.0 | 0.45 | 0.06 | 0.12 | flashs pleins (muzzle, cœur de headshot) |

### Les 5 systèmes Niagara de combat et de mouvement (J14b)

`Content/OVERDRIVE/VFX/Niagara/` — tous **CPU Sim**, `Loop Behavior = Once`,
`Inactive Response = Complete`, spawnés par `SpawnSystemAtLocation(bAutoDestroy = true)`
**sauf `NS_Muzzle`** qui est **attaché** (voir plus bas, J14c).
`bLocalSpace = false` partout **sauf `NS_Muzzle`** (`true` depuis le J14c).
**Chaque durée, couleur, taille et nombre de particules vient de `SPEC_VFX §2`** — rien n'est inventé ici.

> Les couleurs sont les **valeurs linéaires** des tokens de `PALETTE.md §2`, converties selon
> `PALETTE.md §8` (`12_PIEGES §5.31`). Elles sont exposées en **User Parameters** : aucune couleur
> n'est en dur ni dans le système, ni dans le matériau, ni dans le Blueprint.

| Système | Émetteurs | User Params (valeur par défaut) | Source |
|---|---|---|---|
| `NS_Muzzle` | `Flash` (disque, 0.08 s) + `Shards` (4) | `MainColor` `OD_Magenta_Player` `(0.806952, 0.033105, 0.155926, 1)` · `MainSize` **14** *(était 25 — voir J14c)* · `ShardCount` **4** | `SPEC_VFX §2.1` `NS_Laser_Muzzle` |
| `NS_LaserImpact` | `Ring` (60 uu, 0.25 s) + `Shards` (8) | mêmes couleurs · `MainSize` **60** · `ShardCount` **8** | `SPEC_VFX §2.1` `NS_Laser_Impact_Surface` |
| `NS_Headshot` | `Core` (disque navy 60 uu, **0.12 s**) + `Ring` (140 uu, 0.35 s) + `Shards` (16) | `MainColor` magenta · `CoreColor` `OD_Navy_Ink` `(0.010960, 0.008568, 0.029557, 1)` · `MainSize` **140** · `ShardCount` **16** | `SPEC_VFX §2.1` `NS_Laser_Impact_Headshot` — le cœur sombre de `§1.1` règle 3 |
| `NS_EnemyDeath` | `Ring` (amber 200 uu, 0.30 s) + `Shards` (20, navy, 0.60 s, gravité −980) | `MainColor` `OD_Amber_Enemy` `(1.000000, 0.254152, 0.013702, 1)` · `CoreColor` `OD_Navy_Deep` `(0.027321, 0.020289, 0.064803, 1)` · `MainSize` **200** · `ShardCount` **20** | `SPEC_VFX §2.2` `NS_Enemy_Death_Shatter` + `_Ring`, fusionnés en un système |
| `NS_Dash` | `Ring` (200 uu, 0.20 s) + `Shards` (10) | `MainColor` magenta · `MainSize` **200** · `ShardCount` **10** | `SPEC_VFX §2.4` `NS_Dash_Burst` |

Réglages des émetteurs `Shards` (**[À CALIBRER] — décidés au J14b**, la spec ne chiffre que la durée
et le nombre ; `SPEC_VFX §5.2` recette A donne les intervalles de référence) :

| Système | Lifetime (s) | Sprite size (uu) | Sphere radius (uu) | Speed (uu/s) | Gravity Z | Drag |
|---|---|---|---|---|---|---|
| `NS_Muzzle` | 0.06 – 0.10 | **3 – 6** | **3.5** | **140 – 340** | 0 | 3.0 |
| `NS_LaserImpact` | 0.15 – 0.25 | 6 – 14 | 8 | 300 – 800 | 0 | 3.0 |
| `NS_Headshot` | 0.20 – 0.35 | 8 – 18 | 10 | 500 – 1200 | 0 | 3.0 |
| `NS_EnemyDeath` | 0.35 – 0.60 | 10 – 24 | 30 | 400 – 1100 | **−980** | 2.0 |
| `NS_Dash` | 0.12 – 0.20 | 8 – 16 | 20 | 300 – 900 | 0 | 3.0 |

> **Seule la mort a de la gravité**, parce que c'est le seul effet dont les débris doivent *tomber* ;
> partout ailleurs une gravité nulle garde la gerbe lisible pendant les 0.2 s où on la voit.
> Budget `SPEC_VFX §6` respecté : 18 particules au headshot, 21 à la mort, plafond 24.

Variables `Instance Editable` qui portent ces systèmes (⚠️ **sans underscore**, `12_PIEGES §5.110`) :

| Blueprint | Variable | Catégorie | Valeur |
|---|---|---|---|
| `BP_LaserWeapon` | `MuzzleFX` | `FX` | `NS_Muzzle` |
| `BP_LaserWeapon` | `ImpactFX` | `FX` | `NS_LaserImpact` |
| `BP_LaserWeapon` | `HeadshotFX` | `FX` | `NS_Headshot` |
| `BP_LaserWeapon` | `bLastShotWasHeadshot` | `FX` | *(état, non éditable — copié en tête de `ProcessHit`)* |
| `BPC_Dash` | `DashFX` | `FX` | `NS_Dash` |
| `BP_EnemyBase` | `DeathFX` | `FX` | `NS_EnemyDeath` |

> 💀 **Ces valeurs sont écrites à SIX endroits, pas un.** CDO du Blueprint · `ChildActorTemplate`
> (`…_CAT`) pour l'arme · `Dash_GEN_VARIABLE` pour le composant · CDO de **chaque sous-classe**
> d'ennemi · **chaque instance placée** dans `L_Sandbox_Movement`. Mesuré : sans ces écritures,
> toutes valaient `None` en jeu. Détail et arbre de décision : `12_PIEGES §5.27` et `§5.121`.

### Muzzle accroché à l'arme + décal d'impact (J14c — retours de Louis sur le J14b)

**Trois retours après playtest** : *« le muzzle doit rester accroché au pistolet et non au laser qui
est tiré »*, *« rends-le plus petit, il est un peu trop imposant »*, *« ajoute un petit décal à
l'impact sur les murs, genre un petit trou fissuré »*.

#### `NS_Muzzle` — attaché, et deux fois plus petit

| Clé | Avant (J14b) | Après (J14c) | Statut |
|---|---|---|---|
| `NS_Muzzle` — spawn | `Niagara\|SpawnSystemAtLocation` au `Muzzle.GetWorldLocation()` | **`Niagara\|SpawnSystemAttached`** sur le composant **`Muzzle`** de `BP_LaserWeapon`, `LocationType = KeepRelativeOffset`, offset `(0,0,0)`, **`bAutoDestroy = true`** | **FIXE** |
| `NS_Muzzle` — `bLocalSpace` (2 émetteurs) | `false` | **`true`** | **FIXE** |
| `User.MainSize` | 25 uu | **14 uu** *(≈ 56 %)* | **[À CALIBRER] — c'est le curseur de Louis** |
| `Shards` — Uniform Sprite Size | 5 – 11 uu | **3 – 6 uu** | **[À CALIBRER]** |
| `Shards` — Sphere Radius | 6 uu | **3.5 uu** | **[À CALIBRER]** |
| `Shards` — Velocity Speed | 250 – 600 uu/s | **140 – 340 uu/s** | **[À CALIBRER]** |

> ⚠️ **`SpawnSystemAttached` seul ne suffit PAS.** Attacher déplace le *composant* ; avec
> `bLocalSpace = false` les particules restent simulées en **espace monde** et lâchent l'arme dès la
> première frame — exactement le symptôme décrit par Louis. Les deux réglages vont ensemble.
> Les shards ont été réduits du même facteur que le flash : à 250–600 uu/s sur 0.10 s ils
> parcouraient 25–60 uu, soit une gerbe **plus large que le flash lui-même** — c'était l'essentiel
> du « trop imposant ». `SpawnSystemAttached` **n'a pas de pin `Scale`** : rien à corriger de ce côté.

#### `DEC_LaserScorch` — décal d'impact sur l'environnement

`Content/OVERDRIVE/Art/Decals/DEC_LaserScorch` — matériau de décal, **`MD_DeferredDecal` /
`BLEND_Translucent` / `MSM_DefaultLit`**, 31 expressions, **zéro texture**.
Il **assombrit** : `BaseColor = ScorchColor` (`OD_Navy_Ink`) pondéré par l'opacité.
Sur une ville blanche en plein jour, c'est la seule façon de le voir (`PALETTE.md §1`).

Forme procédurale — un trou sombre + des fissures radiales :

```
Off      = TexCoord0 − (0.5, 0.5)
d        = Length(Off)
sw       = |Sin( Atan2(Off.y, Off.x)/2π × CrackCount )|
crack    = (1 − SmoothStep(0, CrackWidth, sw)) × (1 − SmoothStep(HoleRadius, CrackReach, d))
hole     = 1 − SmoothStep(HoleRadius − HoleSoftness, HoleRadius, d)
Opacity  = Saturate(hole + crack) × ScorchOpacity
```

| Paramètre du matériau | Groupe | Défaut | Statut | Note |
|---|---|---|---|---|
| `CrackCount` | `Shape` | **6** | **[À CALIBRER] — décidé au J14c** | Nombre de fissures radiales. Une valeur **impaire** en produit une de plus (couture à ±π) |
| `CrackWidth` | `Shape` | **0.22** | **[À CALIBRER]** | Épaisseur angulaire d'une fissure. 0 = pas de fissures, juste le trou |
| `CrackReach` | `Shape` | **0.40** | **[À CALIBRER]** | Longueur des fissures en UV. ⚠️ **ne jamais dépasser 0.48** : au-delà le décal touche le bord de son quad et on voit un carré |
| `HoleRadius` | `Shape` | **0.12** | **[À CALIBRER]** | Rayon du trou central en UV (0.5 = bord du décal) |
| `HoleSoftness` | `Shape` | **0.05** | **[À CALIBRER]** | Fondu du bord du trou |
| `ScorchOpacity` | `Color` | **0.85** | **[À CALIBRER]** | Opacité globale. À 1.0 le trou est un noir plein |
| `ScorchRoughness` | `Color` | **0.85** | **[À CALIBRER]** | Écrit dans le GBuffer, tue le spéculaire à l'impact |
| `ScorchColor` | `Color` | `(0.010960, 0.008568, 0.029557, 1.0)` | **FIXE** | `OD_Navy_Ink` `#1B1730`, **linéaire** (`PALETTE.md §8`) |

Clés `Instance Editable` de `BP_LaserWeapon` (catégorie `FX`) qui pilotent le spawn :

| Variable | Type | Défaut | Statut | Note |
|---|---|---|---|---|
| `ScorchDecal` | `MaterialInterface` | `DEC_LaserScorch` | **FIXE** | Mettre `None` **désactive** proprement les décals (le `SpawnDecal` rend `null`, l'`IsValid` coupe) |
| `ScorchDecalSize` | `Vector` | **`(12, 20, 20)`** | **[À CALIBRER] — décidé au J14c** | Demi-extents du box de projection. **X = profondeur** dans le mur ; **Y/Z = 20 → 40 uu de diamètre**, la valeur de `SPEC_VFX §2.1` |
| `ScorchLifeSpan` | `float` | **4.0 s** | **[À CALIBRER]** | `SPEC_VFX §2.1` : « 4 s fade ». **C'est la borne d'accumulation** — voir ci-dessous |
| `ScorchFadeDuration` | `float` | **1.5 s** | **[À CALIBRER]** | Fondu de sortie. `SetFadeOut(StartDelay = LifeSpan − FadeDuration, Duration = FadeDuration, DestroyOwnerAfterFade = false)` |

> **Borne d'accumulation, chiffrée.** `Laser_FireCooldown = 0.18 s` (§11) → au plus
> `4.0 / 0.18 ≈ 22` décals vivants simultanément, et **jamais plus**, quel que soit le nombre de
> tirs — et encore, seuls les tirs qui ratent un ennemi en posent un. Chaque décal se détruit par
> son `LifeSpan`. Baisser `ScorchLifeSpan` réduit le plafond proportionnellement.
>
> ⚠️ **`DestroyOwnerAfterFade` vaut `true` par défaut sur `SetFadeOut`, et c'est un piège.**
> Le propriétaire d'un décal créé par `SpawnDecalAtLocation` est le **`WorldSettings`** :
> le laisser à `true` détruirait les réglages du monde. Il est posé à `false` et relu.
>
> ⚠️ **`DecalSize` vaut `(0,0,0)` par défaut** sur le nœud Blueprint — même famille que le pin
> `Scale` de `SpawnSystemAtLocation` : décal invisible, zéro erreur.

**Où c'est branché, et pourquoi là.** `BP_LaserWeapon.ProcessHit`, sur le pin **`CastFailed`** du
`CastToBPI_Damageable` **déjà présent** — c'est-à-dire exactement la ligne de `SPEC_COMBAT §3.5`.
Un ennemi implémente `BPI_Damageable`, donc le cast réussit et **aucun décal n'est posé sur lui** :
il meurt, se ragdoll et se dissout, un décal collé dessus serait absurde. Aucune seconde information
n'a été inventée. `ProcessHit` n'est appelé que sous `bBlockingHit == true` (vérifié dans
l'`EventGraph`), donc il n'y a pas de décal en l'air sur un tir à vide.

### Socle VFX — `M_VFX_Beam` et `MI_VFX_Trail` (J14f)

`Content/OVERDRIVE/VFX/Materials/M_VFX_Beam` — le 2ᵉ master de `SPEC_VFX §7`, celui des **rubans**.
Il existe parce que `NS_LaserBeam` tournait encore sur `/Niagara/DefaultAssets/DefaultRIbbonMaterial`,
**mesuré `BLEND_Additive` / `MSM_Unlit` / `TwoSided = false`** — le piège `12_PIEGES §5.126`.

`M_VFX_Beam` : `MD_Surface` · **`BLEND_Translucent`** · `MSM_Unlit` · `TwoSided` ·
`bUsedWithNiagaraRibbons` · **24 expressions**. Chaîne construite :

```
v        = |TexCoord0.g − 0.5| × 2                         ← 0 au centre du ruban, 1 aux deux bords
t        = SmoothStep(CoreWidth, CoreWidth + OutlineWidth, v)
rgb      = Lerp(ParticleColor.rgb, OutlineColor, t)        ← cœur saturé, bords navy
Emissive = rgb × Intensity
edge     = 1 − SmoothStep(1 − SoftEdge, 1, v)
Opacity  = edge × ParticleColor.A × Fade
```

⚠️ **`ParticleColor` et non `VertexColor`**, contrairement à `M_VFX_Unlit` : c'est le nœud que
`DefaultRIbbonMaterial` utilise lui-même (relu dans le moteur, pas supposé). Aucune couleur en dur.

| Paramètre | Groupe | Défaut master | `MI_VFX_Trail` | Statut | Note |
|---|---|---|---|---|---|
| `CoreWidth` | `Shape` | **0.60** | **0.45** | **[À CALIBRER] — décidé au J14f** | Fraction de la demi-largeur qui reste à la couleur de particule. Le master penche vers le cœur parce que le faisceau ne fait que `BeamWidth = 4 uu` : à 0.45 il ne resterait presque plus de magenta |
| `OutlineWidth` | `Shape` | **0.25** | **0.35** | **[À CALIBRER]** | Largeur de la transition vers `OutlineColor`. ⚠️ `SPEC_VFX §7` : **jamais 0 sans raison écrite** |
| `SoftEdge` | `Shape` | **0.10** | **0.12** | **[À CALIBRER]** | Fondu d'alpha au bord extérieur |
| `Intensity` | `Color` | **1.0** | 1.0 | **[À CALIBRER]** | Multiplicateur d'émissif. Le monter **délave** (`SPEC_VFX §7.1`) : épaissir le contour d'abord |
| `Fade` | `Color` | **1.0** | 1.0 | **[À CALIBRER]** | Multiplicateur global d'opacité |
| `OutlineColor` | `Color` | `(0.010960, 0.008568, 0.029557, 1.0)` | hérité | **FIXE** | `OD_Navy_Ink` `#1B1730`, **linéaire** (`PALETTE.md §8`) |

> **Ce que le master n'implémente pas**, par rapport au tableau de `SPEC_VFX §7` : `GlowFalloff`
> et `ScrollSpeed`. Aucun des deux n'était nécessaire aux deux rubans du jour ; les ajouter est un
> travail borné le jour où un système les demande. `Fade` porte le nom de la spec.

### `NS_Dash_Trail` (J14f)

`Content/OVERDRIVE/VFX/Niagara/NS_Dash_Trail` — 1 émetteur `Trail`, **CPU Sim**,
`Loop Behavior = Once`, `Ribbon Renderer` sur `MI_VFX_Trail`, `CurveTension = 0.5`
(`SPEC_VFX §5.2` recette C : sans tension, un ruban à 5625 uu/s devient une ligne brisée).

⚠️ **`bLocalSpace = false`, et c'est volontaire.** `12_PIEGES §5.133` impose `true` pour un effet
*solidaire* de son support (le muzzle). Une **traînée** demande l'inverse : les points du ruban
doivent **rester derrière** le joueur. À `true`, ils seraient tous écrasés sur le composant et il
n'y aurait plus de traînée du tout.

| User Param | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `TrailColor` | `(0.806952, 0.033105, 0.155926, 1.0)` | LinearColor | **FIXE** | `OD_Magenta_Player` `#E8336E`, **linéaire** (`PALETTE.md §8`) |
| `TrailWidth` | **40** | uu | **[À CALIBRER]** | `SPEC_VFX §2.4` : « épaisseur 40 uu » |
| `TrailLife` | **0.20** | s | **[À CALIBRER]** | Durée de vie d'un point du ruban = le « + 0.2 s fade » de `SPEC_VFX §2.4` |
| `TrailDuration` | **0.16** | s | **FIXE — miroir de `Dash_Duration` (§8)** | Durée d'émission. ⚠️ **Deux vérités potentielles** : si `Dash_Duration` bouge, celle-ci doit bouger avec. Une traînée plus longue que le dash pendrait derrière le joueur après la fin du mouvement |
| `TrailSpawnRate` | **120** | /s | **[À CALIBRER] — décidé au J14f** | ≈ 19 points sur 0.16 s, soit un point tous les ~47 uu à la vitesse de dash. `SPEC_VFX §5.2` propose 60/s ; à 5625 uu/s ça faisait un point tous les 94 uu, trop grossier |

Fondu **sans courbe** : `Ribbon Width Scale` et `Scale Alpha` reçoivent le dynamic input
`OneMinusFloat(Particles.NormalizedAge)`. Le ruban s'affine et s'efface linéairement sur `TrailLife`.
C'est ce qui évite d'écrire un `CurveFloat`, qu'**aucun outil ne sait remplir** (`12_PIEGES §5.114`).

Clés `Instance Editable` de `BPC_Dash`, catégorie `FX` (⚠️ **sans underscore**, `12_PIEGES §5.110`) :

| Variable | Type | Défaut | Statut | Note |
|---|---|---|---|---|
| `DashTrailFX` | `NiagaraSystem` | `NS_Dash_Trail` | **FIXE** | Mettre `None` **désactive** proprement la traînée : `SpawnSystemAttached` sur un template nul ne fait rien |
| `DashTrailOffset` | `Vector` | **`(0, 0, −40)`** | **[À CALIBRER] — décidé au J14f** | Décalage **local** du point d'émission par rapport au centre de la capsule. Aucune source ne dit d'où part la traînée. À `(0,0,0)` elle naît à hauteur de poitrine, donc quasiment dans le near plane de la caméra FP ; à −40 elle part au niveau des hanches et se lit en vision périphérique. C'est le premier curseur à bouger si Louis ne la voit pas |

Spawn : `BPC_Dash.StartDash`, **`Niagara|SpawnSystemAttached`** sur `CachedCharacter.CapsuleComponent`,
`LocationType = KeepRelativeOffset`, **`bAutoDestroy = true`** (son défaut est `false` → composant
attaché à vie, `12_PIEGES §5.133`).

### Un seul magenta joueur (J14f)

Deux valeurs linéaires concurrentes ont cohabité pour `OD_Magenta_Player` `#E8336E` jusqu'au J14f.
**Arbitrage appliqué : `PALETTE.md §8` fait autorité** (`D3`), et R3 interdit deux vérités.

| Porteur | Ancienne valeur | **Valeur retenue** |
|---|---|---|
| `LaserDebug_LineColor` → `BP_LaserWeapon.BeamColor` | `(0.910, 0.200, 0.431, 1.0)` | **`(0.806952, 0.033105, 0.155926, 1.0)`** |
| `TargetDebug_HitSphereColor` → `BP_TargetDummy.DebugHitSphereColor` | `(0.910, 0.200, 0.431, 1.0)` | **`(0.806952, 0.033105, 0.155926, 1.0)`** |
| `NS_LaserBeam.User.BeamColor` | `(0.910, 0.200, 0.431, 1.0)` | **`(0.806952, 0.033105, 0.155926, 1.0)`** |

L'ancienne valeur était le **HEX divisé par 255** — une conversion fausse, qui donne un magenta
délavé. La nouvelle est la conversion sRGB → linéaire correcte, déjà portée par le hitmarker,
le muzzle et les 5 systèmes du J14b. **Conséquence voulue : le faisceau devient plus saturé et
s'accorde enfin au muzzle.** Retour arrière = recoller `(0.910, 0.200, 0.431)` sur les 3 porteurs.

---

## 17. Niveaux

| Clé | Valeur | Statut |
|---|---|---|
| Durée cible première completion | 90–180 s | À CALIBRER |
| Durée cible run expert | 55–65 % du temps débutant | À CALIBRER |
| Ennemis par niveau | 15–30 | À CALIBRER |
| Checkpoints par niveau | 0–2 | À CALIBRER |
| Largeur mini d'un couloir de vitesse | 800 uu | À CALIBRER |
| Hauteur mini d'un espace de vitesse | 600 uu | À CALIBRER |
| Distance mini entre 2 murs de wall ride opposés | 600 uu | À CALIBRER |
| Distance maxi entre 2 murs de wall ride opposés | 1400 uu | À CALIBRER |
| **Distance de référence entre 2 murs opposés** | **1000 uu** | **VALIDÉ 2026-08-19** |

> **`1000 uu` est l'écartement de référence pour tout couloir de wall ride** (playtest J6).
> Les 3 écartements ont été construits et joués côte à côte dans le sandbox (zone E, `SPEC_MOVEMENT §13.2`) :
> avec `WallJump_AwayVelocity = 700`, **600 uu** était le meilleur ; passé à **1000**, c'est **1000 uu**
> qui gagne. Les deux bornes restent valables — 600 pour un couloir serré et nerveux, 1400 pour un
> espace ouvert — mais **c'est 1000 qui sert de défaut** dans `L_W1_*`.

---

## 18. Run & vies

Cf. `Docs/11_ARBITRAGES.md D1` pour la règle complète de portée des données.

| Clé | Valeur | Unité | Statut | Note |
|---|---|---|---|---|
| `Run_MaxLives` | 3 | — | À CALIBRER | vies pour **toute la run** (8 niveaux), jamais rechargées |
| `Run_LivesRefillOnBoss` | false | bool | À CALIBRER | levier de secours si 3 vies s'avère trop sévère |
| `Run_LevelCount` | 8 | — | — | 6 niveaux + 2 boss |
| `Score_DeathPenalty` | voir §14 | pts | À CALIBRER | s'applique **en plus** de la perte de vie |
| `RunFailed_ScreenDuration` | 4.0 | s | À CALIBRER | avant retour au menu, skippable |

> ⚠️ **`Run_MaxLives = 3` sur 8 niveaux est agressif.** C'est le choix de Louis et il donne au jeu
> une vraie condition de défaite. Points de bascule à surveiller en playtest :
> - taux d'échec de run > 70 % chez un joueur qui connaît les niveaux → passer à 5,
>   ou activer `Run_LivesRefillOnBoss`
> - joueur qui n'ose plus prendre la ligne rapide → le système punit le risque,
>   ce qui contredit le pilier MOMENTUM. C'est le signal d'alarme le plus important.

---

## 19. Historique des calibrations

| Date | Clé | Ancien | Nouveau | Raison | Statut |
|---|---|---|---|---|---|
| 2026-08-18 | *(section §18)* | — | `Run_MaxLives = 3` | Arbitrage de Louis : ajout d'une condition de défaite | À CALIBRER |
| 2026-08-18 | `Speed_IdleThreshold` (§3) | — | `50` uu/s | J2 : la résolution d'état a besoin d'un seuil `Idle`, absent de la doc | À CALIBRER |
| 2026-08-18 | `Input_MoveDeadZone` (§3) | — | `0.05` | J2 : `SPEC_MOVEMENT §7/§8` utilisait `0.05` en dur, la clé n'existait nulle part | À CALIBRER |
| 2026-08-19 | `AirStrafe_WishSpeedCap` (§7) | `60` | `150` | **Playtest J3 de Louis** : « ça demande de trop bouger la souris ». Valeur de Quake non rééchelonnée — fenêtre de gain 2,5× trop étroite pour notre vitesse | *(remplacé, cf. ligne suivante)* |
| 2026-08-19 | `AirStrafe_WishSpeedCap` (§7) | `150` | **`1500`** | **Playtest J3 n°3** : « en Z+Q avec la caméra dans le bon côté, ça ne compte pas comme un strafe ». Mauvais **modèle** : Quake 1/CPMA (touche latérale seule) au lieu de Quake 3 (diagonale + souris). `WishSpeedCap = Speed_SprintCap` | **VALIDÉ** |
| 2026-08-19 | `AirStrafe_SpeedGainPerSec` (§7) | `300` | `1200` | Idem : c'est le clamp qui bornait le gain, à l'échelle de Quake (320 u/s) et non de la nôtre (1500 uu/s) | À CALIBRER |
| 2026-08-19 | `AirStrafe_MaxAccel` (§7) | `2500` | `4000` | Doit rester au-dessus de `SpeedGainPerSec`, sinon il redevient le clamp actif | À CALIBRER |
| 2026-08-19 | `AirStrafe_GainAngleMax` (§7) | `45` | `60` | Élargit la fenêtre angulaire de gain : seuil `cos(150°) = −0.866` au lieu de `cos(135°) = −0.707` | À CALIBRER |
| 2026-08-19 | `AirStrafe_AirControl` (§7) | `0.55` | `0.85` | **Playtest J3** : « aucune sensation de contrôle aérien » | À CALIBRER |
| 2026-08-19 | `Accel_Air` (§3) | `2500` | `4000` | Idem — c'est le multiplicande de `AirControl` : `0.85 × 4000 = 3400 uu/s²` de contrôle aérien | À CALIBRER |
| 2026-08-19 | `Dash_FOVReturnSpeed` (§8) | — | `8.0` | J5 : le retour du FOV après le kick avait besoin d'une vitesse d'interpolation, la clé n'existait nulle part | À CALIBRER |
| 2026-08-19 | `Dash_GravityScale` (§8) | `0.0` | *(inchangé)* | J5 : passée **INACTIVE**. `DriveCMC` réécrit `GravityScale` chaque frame ; l'apesanteur vient de la réécriture de `Velocity` (**D31**) | INACTIVE |
| 2026-08-19 | `Dash_ZLockOnGround` (§8) | `true` | *(inchangé)* | **Playtest J5 de Louis** : « j'aimerais un dash qui me propulse dans la direction de mon regard, pas que à l'horizontale ». Le dash suit le regard partout → clé passée **INACTIVE** (**D37**) | INACTIVE |
| 2026-08-19 | `WallRide_DetachDotThreshold` (§9) | — | `0.7` | J6 : `SPEC_MOVEMENT §9.2` utilisait `0.7` en dur, la clé n'existait nulle part (R3) | À CALIBRER |
| 2026-08-19 | `WallRide_DetachHoldTime` (§9) | — | `0.1` | J6 : idem, `0.1 s` en dur dans la spec | À CALIBRER |
| 2026-08-19 | `WallRide_MissedTraceTolerance` (§9) | — | `2` | J6 : « 2 évaluations consécutives » de `§9.2` était une constante de spec, pas une clé (R3) | À CALIBRER |
| 2026-08-19 | `WallRide_CameraTilt` (§9) | `12` | *(inchangé)* | J6 : passée EN ATTENTE (D46)… puis **câblée le jour même** sur retour de Louis (**D49**). `12°` conservé | À CALIBRER |
| 2026-08-19 | `WallRide_MaxDuration` (§9) | `2.0` | **`0`** | **Playtest J6 de Louis** : « j'aimerais vraiment avoir un temps d'accroche sur le mur infini ». `0` désactive la sortie par durée (**D47**) | INACTIVE |
| 2026-08-19 | `WallRide_GravityScale` (§9) | `0.25` | **`0`** | **Playtest J6** : « on perd de la verticalité trop vite… on ne descend pas petit à petit du mur ». Altitude verrouillée (**D47**) | INACTIVE |
| 2026-08-19 | `WallRide_UpwardBoost` (§9) | `250` | **`0`** | **Playtest J6** : « quand on touche le mur on s'y attache **à l'horizontale** ». Plus de pop vertical à l'accroche (**D47**) | INACTIVE |
| 2026-08-19 | `WallRide_SpeedRetention` (§9) | `0.98` | **`1.0`** | **Playtest J6** : « on ne gagne ni en speed ni on en perd quand on court sur le mur, on conserve exactement la même ». Vérifié : `entrySpeed == rideSpeed` au dix-millième (**D47**) | À CALIBRER |
| 2026-08-19 | `WallJump_ZVelocity` (§9) | `800` | **`1200`** | **Playtest J6** : « le saut du mur est trop faible, il faudrait un peu plus de verticalité ». **Cause trouvée** : 800 était **sous** `Jump_ZVelocity` (900) — le wall jump sautait moins haut qu'un saut normal (**D48**) | À CALIBRER |
| 2026-08-19 | `WallJump_AwayVelocity` (§9) | `700` | **`1000`** | **Playtest J6** : « se décoller un peu plus du mur » (**D48**) | À CALIBRER |
| 2026-08-19 | `WallRide_CameraTiltSpeed` (§9) | — | `10` | J6 : le roulis a besoin d'une vitesse d'interpolation, la clé n'existait nulle part (**D49**) | À CALIBRER |
| 2026-08-20 | `Dash_RequiresSurfaceTouch` (§8) | — | `true` | **Retour de Louis manche en main (J8quinquies)** : « sur un long saut on ne puisse pas spam les dash […] là on peut limite voler en spammant les dash ». Nouvelle clé, filet de sécurité si le playtest rejette la règle (**D57**) | À CALIBRER |
| 2026-08-21 | `Death_RagdollDuration` (§13) | `0` | **`1.5`** | **J12bis** — la dette d'échelle du J12 est payée, le ragdoll est rallumé. Validé manche en main : *« tout fonctionne parfaitement au niveau du ragdoll, j'adore »* | **VALIDÉ** |
| 2026-08-21 | `Enemy_MeshScale` (§13) | `2.0` | **`1.0`** | **J12bis** — `SK_Enemy_Grunt` fait désormais 360 uu nativement. **Effet en jeu nul** : 180×2 = 360×1. Vérifié sur acteur avant/après | **VALIDÉ** |
| 2026-08-21 | `Enemy_HeadHitboxRadius` (§13) | `43` | **`86`** | **J12bis** — compense exactement la perte du ×2 hérité du mesh. Effet en monde **inchangé : 86 uu**. ⚠️ La doc annonçait `22.5`, elle avait dérivé du littéral du Blueprint | **VALIDÉ** |
| 2026-08-21 | `Enemy_HeadHitboxHeight` (§13) | `158` | **`316`** | **J12bis** — idem. Centre à **316 uu au-dessus des pieds**, inchangé. La doc annonçait `165` | **VALIDÉ** |
| 2026-08-21 | `Enemy_CapsuleHalfHeight` (§13) | *(doc : `150`)* | **`180`** | **J12bis** — **correction de DOC, pas de valeur** : le graphe dit `180` depuis toujours. La capsule fait 360 uu et couvre toute la silhouette, contrairement à ce que §13 affirmait (*« s'arrête au cou »*) | À CALIBRER |
| 2026-08-21 | `Death_ImpulseFromDamage` (§13) | `0` *(inerte depuis le J12)* | `400` → **`900`** | **J12bis** — demandé par Louis : *« un petit impulse pour qu'il parte un peu en arrière quand on le tue au pistolet laser »*, puis *« tu peux en rajouter un peu plus »*. Vitesse ajoutée dans la direction `−HitNormal`. Câblée par `BP_EnemyBase.ApplyDeathImpulse` | **VALIDÉ** |
| 2026-08-21 | Limites du ragdoll (§13) | `45°/45°/45°` partout, **2 épaules en `Free`** | table par articulation (`10°` à `50°`) | **J12bis** — 1ᵉʳ essai : *« un amas de bras et de jambes »*. Les 2 épaules rebranchées au J12 n'avaient **jamais** reçu de limites. ⚠️ **Ce n'est pas ce qui a réglé le problème** — cf. ligne suivante | À CALIBRER |
| 2026-08-21 | `PHYS_Enemy_Grunt` **régénéré** (§13) | 21 corps saisis en unités d'os | **16 corps, 15 contraintes, en uu** | **J12bis** — les limites angulaires seules ne changeaient **rien** : mettre les corps à ×200 ne met pas à l'échelle les **repères** des contraintes, et tout se repliait sur l'origine. Régénéré au lieu d'être rafistolé — possible seulement parce que l'échelle est réparée (**11 rayons distincts** au lieu du plancher `0.505` du J12) | **VALIDÉ** |
| 2026-08-21 | **6 clés de silhouette** (§13) | littéraux en dur dans `BP_EnemyBase.ApplyEnemyVisuals` | **`PDA_EnemyData`, catégorie `Silhouette`** | **J12bis, soir** — entorse à R3 signalée au contrôle de fin de journée et corrigée sur demande de Louis. `CapsuleRadius` `70` · `CapsuleHalfHeight` `180` · `MeshScale` `1` · `MeshOffsetZ` `−180` · `HeadHitboxRadius` `86` · `HeadHitboxHeight` `316`. Désormais **per-archétype**. Valeurs inchangées (0 écart sur les 6 Grunts posés), et câblage **prouvé** : DataAsset à `71` + recompilation → l'acteur lit `71` | **VALIDÉ** |
| 2026-08-21 | `PHYS_Enemy_Grunt_Auto` (§13) | nom temporaire | **`PHYS_Enemy_Grunt`** | **J12bis, soir** — l'ancien (21 corps, unités d'os) supprimé après vérification qu'aucun asset ne le référençait. Un seul Physics Asset, au nom prescrit par `SPEC_ENEMIES §8` | — |
| 2026-08-21 | `Melee_Knockback` (§12) | `3500` | `2800` → `4500` → `5500` → **`2700`** | **J11, 4 playtests.** La clé a fait l'aller-retour parce que sa **signification** a changé deux fois : `D63` a sorti le pitch de la direction (tout part dans la distance), puis `D65` a divisé la traînée par 4 (il en faut donc bien moins). Lire cette valeur seule ne dit rien — elle se lit **avec `Knockback_AirDrag`** | **VALIDÉ** |
| 2026-08-21 | `Melee_KnockbackUp` (§12) | `300` | **`600`** | **J11 `D65`** : à 300 l'apex faisait 46 uu, l'arc était invisible et l'éjection rasait le sol | **VALIDÉ** |
| 2026-08-21 | `Melee_KnockbackPitchBoost` (§12) | — | **`500`** | **J11 `D64`** : *« un peu plus de verticalité, il rase un peu trop le sol quand on vise haut »*. Vertical **ajouté** selon `sin(pitch)`, borné par la clé — jamais retiré à l'horizontale | **VALIDÉ** |
| 2026-08-21 | `Knockback_AirDrag` (§13) | — | `2.5` → **`0.6`** | **J11 `D61` puis `D65`.** Créée pour donner du poids (`FallingLateralFriction` valait 0 : vitesse **constante** en vol). Puis divisée par 4 : à 2.5 la constante de temps (0.4 s) était 4× plus courte que le vol, l'horizontale mourait avant la fin et la trajectoire n'était plus une parabole. **Règle : `1/AirDrag ≥ t_air`** | **VALIDÉ** |
| 2026-08-21 | `Knockback_MaxFlightTime` (§12) | `1.2` | **`2.5`** | **J11 `D65`** : anti-blocage, pas un curseur — doit dépasser le vol le plus long (2.24 s au zénith), sinon il coupe la fenêtre de slam en plein vol | À CALIBRER |
| 2026-08-21 | `WallSlam_MinImpactSpeed` (§12) | `1500` | `900` → **`700`** | **J11 `D61`/`D65`** : doit rester **sous la vitesse de fin de vol la plus basse** (702 uu/s), sinon le slam cesse silencieusement de marcher en fin de lob | **VALIDÉ** |
| 2026-08-21 | `Melee_Range` (§12) | `220` | **`400`** | **J11 `D66`, playtest** : *« il faut vraiment être collé, avec la vitesse ça casse un peu le rythme »* | **VALIDÉ** |
| 2026-08-21 | `Melee_Radius` (§12) | `60` | **`120`** | **J11 `D66`** : portée utile = `Range + Radius + rayon cible`, soit ~350 → **~590 uu**. Plafond raisonnable — le trace ne teste aucune occlusion | **VALIDÉ** |
| 2026-08-21 | `Knockback_RecoverTime` (§12) | `0.8` | *(inchangé)* | **J11** : passe **`INACTIVE`** — aucune anim de relevé n'existe (J13), la clé n'est lue par personne. Écrit plutôt que laissé croire qu'elle règle quelque chose (`12_PIEGES §6.24`) | INACTIVE |
| 2026-08-21 | `HitStopMeleePriority` (§16) | — | **`20`** | **J11** : barème `SPEC_COMBAT §5.4` (`Headshot 10 · WallSlam 20 · Boss 30`). **FIXE**, pas un curseur | FIXE |
| 2026-08-21 | `HitmarkerFadeInTime` (§16) | — | **`0.03`** | **J11 `D66`** : fondu d'entrée du hitmarker. Le fondu de sortie prend tout le reste du palier | À CALIBRER |
| 2026-08-21 | `HeatBarFillSpeed` (§16) | — | **`9.0`** | **J11 `D66`** : vitesse d'`FInterpTo` du remplissage de la jauge de chaleur | À CALIBRER |
| 2026-08-21 | `MoveSpeed` Tank (§13) | `250` | **`150`** | **J13-anim** : `A_Tank_Walk` implique **136 uu/s** au sol (foulée mesurée, 109 uu en jeu). À `250` il fallait lire le cycle à `1.84×`, ce qui détruit le poids de la marche. À `150` le facteur tombe à **`1.10×`**, moins que `A_Enemy_Run` (`1.18×`) déjà validé. Sert aussi le fantasme du péage. **Curseur unique si le Tank devient inoffensif : remonter vers 200** | À CALIBRER |
| 2026-08-23 | `Melee_KnockbackSpeedInfluence` (§12) | — | **`1.0`** | **J14d `D74`** — clé neuve. Demande de Louis : *« quand on pousse un ennemi il soit propulsé proportionnellement à ma speed »*. `0` = retour arrière **bit-à-bit**, c'est le contrôle de non-régression du `Melee_Knockback` validé sur 4 playtests | [À CALIBRER] |
| 2026-08-23 | `Melee_KnockbackSpeedRef` (§12) | — | **`2000`** | **J14d `D74`** — clé neuve. Vitesse pivot où le multiplicateur vaut exactement 1. Calée sur la croisière **mesurée** (*« aux alentours des 1900 2300 »*), donc le ressenti `D65` est inchangé là où Louis passe son temps | [À CALIBRER] |
| 2026-08-23 | `Melee_KnockbackSpeedMultMin` / `MultMax` (§12) | — | **`0.5` / `1.6`** | **J14d `D74`** — clés neuves. Bornes du multiplicateur. Sans elles, un joueur à l'arrêt annulerait le knockback et un pic de dash enverrait l'ennemi hors du niveau. **Doivent encadrer 1**, sinon `Influence = 0` cesse d'être neutre | [À CALIBRER] |
| 2026-08-23 | `SpeedLines_StartSpeed` (§16) | `2500` | **`1900`** | **J14d** — *« 3000 uu/s c'est vraiment beaucoup, en moyenne […] 1900 2300 »*. À 2500 les traits étaient à **zéro** pendant toute la conduite normale : famille `12_PIEGES §6.24`, une clé qui ne pilote rien | [À CALIBRER] |
| 2026-08-23 | `SpeedLines_FullSpeed` (§16) | `5000` | **`3000`** | **J14d** — 5000 n'était atteint par aucune trajectoire du jeu (dash et sortie de wall ride plafonnent vers 4000–4500) | [À CALIBRER] |
| 2026-08-23 | `CF_FOVBySpeed` clés 2 et 3 (§16) | `1500 → 0` / `4000 → 25` | **`1800 → 0`** / **`3000 → 25`** | **J14d** — même cause. ⚠️ **Saisie à la MAIN par Louis**, aucun outil n'écrit un `CurveFloat` (`12_PIEGES §5.114`) : tant qu'il ne l'a pas fait, cette ligne décrit une **intention**, pas l'état de l'asset | [À CALIBRER] |
| 2026-08-24 | `LaserDebug_LineColor` (§16) | `(0.910, 0.200, 0.431)` | **`(0.806952, 0.033105, 0.155926)`** | **J14f** — arbitrage rendu : `PALETTE.md §8` fait autorité (`D3`) et R3 interdit deux vérités concurrentes. L'ancienne valeur était le HEX ÷ 255, pas une conversion sRGB→linéaire. Écrit sur `BP_LaserWeapon` (CDO + `…_CAT`) **et** sur `NS_LaserBeam.User.BeamColor`. **Conséquence voulue : faisceau plus saturé, accordé au muzzle** | [À CALIBRER] |
| 2026-08-24 | `TargetDebug_HitSphereColor` (§16) | `(0.910, 0.200, 0.431)` | **`(0.806952, 0.033105, 0.155926)`** | **J14f** — même cause. La clé impose d'être *strictement identique* à `LaserDebug_LineColor`. Écrit sur le CDO **et sur les 7 dummies placés** (`12_PIEGES §5.127`) | [À CALIBRER] |
| 2026-08-24 | `M_VFX_Beam` `CoreWidth` / `OutlineWidth` (§16) | — | **`0.60` / `0.25`** | **J14f** — clés neuves du master ruban. Le master penche vers le cœur parce que `BeamWidth = 4 uu` ; `MI_VFX_Trail` (ruban de 40 uu) penche vers le contour (`0.45` / `0.35`) | [À CALIBRER] |
| 2026-08-24 | `TrailWidth` / `TrailLife` / `TrailDuration` / `TrailSpawnRate` (§16) | — | **`40` / `0.20` / `0.16` / `120`** | **J14f** — User Params de `NS_Dash_Trail`. Les trois premières viennent de `SPEC_VFX §2.4` et de `Dash_Duration` (§8) ; `TrailSpawnRate` est **décidée ici** (la spec dit « 1 ribbon » sans cadence) | [À CALIBRER] |
| 2026-08-24 | `DetectionRange` Grunt (§13) | `3000` | **`6000`** | **J15**, demandé par Louis. `SPEC_LEVELDESIGN §5.1` dimensionne les niveaux **1 à 3 pour 3 000 uu/s**, et `§8.1` exige à cette vitesse **6 000 uu** de visibilité pour un ennemi **qui attaque** — à 3 000 le Grunt se réveillait quand le joueur était à **1.5 s** de lui, soit une embuscade. **Mesuré en PIE, sonde discriminante** : `engagedCount` = **0 à 6 500 uu**, **1 à 5 500**, **3 à 3 000** (test fait dans cet ordre, l'hystérésis de 400 uu du `BP_LevelManager` fausserait l'inverse). ⚠️ Sans effet sur la charge CPU : `EnemyMaxEngagedSimultaneous = 8` plafonne toujours le nombre d'engagés | À CALIBRER |
| 2026-08-24 | `MoveSpeed` / `AttackRange` Grunt (§13) | `550` / `200` | **`700` / `700`** | **Correction de doc, pas de gameplay** : l'asset portait déjà ces valeurs (retunées au J13 sans mise à jour du tableau). Relevées en relisant `DA_Enemy_Grunt` pour la ligne ci-dessus | À CALIBRER |
| 2026-08-24 | `DashTrailOffset` (§16) | — | **`(0, 0, −40)`** | **J14f** — clé neuve, **décidée faute de source** : aucune spec ne dit d'où part la traînée. À `(0,0,0)` elle naît quasiment dans le near plane de la caméra FP. Premier curseur si Louis ne la voit pas | [À CALIBRER] |
| 2026-08-24 | `WallJump_ForwardBoost` (§9) | `300` | `100` puis **`0`** | **Playtest J17 de Louis**, deux passes. 1ʳᵉ : *« le boost est un peu trop abusé, 3 sauts et on est à 3500 »* → `100`. **Insuffisant, mesuré manche en main : « je sors encore à 3200 »** — parce que le gain vient surtout de `AwayVelocity` en quadrature. 2ᵉ : *« il faudrait vraiment réduire la poussée latérale aussi ainsi que la poussée forward, c'est trop broken »* → `0` | INACTIVE |
| 2026-08-24 | `WallJump_AwayVelocity` (§9) | `1000` | **`700`** | **Playtest J17, 2ᵉ passe.** C'est la clé **dominante** du gain de vitesse (quadrature) : à `Fwd 0 / Away 1000` une chaîne de 4 sauts gagnait encore +748. Avec `700` : **+393**. ⚠️ **Effet de bord mesuré** : la portée latérale passe de 1020 à **714 uu**, donc un couloir de wall ride de 1000 (`§17`) ne se traverse plus en un saut | ⚠️ À CALIBRER |
| 2026-08-24 | `WallRide_SameWallCooldown` (§9) | `0.6` | **`0.3`** | **Playtest J17 de Louis** : *« il faudrait diminuer de moitié le cooldown pour re-ride le même mur, là on se sent bloqué c'est pas ce que je veux »*. Division par deux exacte, comme demandé | ⚠️ À CALIBRER |
| 2026-08-24 | `WallRide_SameWallCooldown` (§9) | `0.3` | **`0.6`** | **Playtest J17, 3ᵉ passe** : *« rallonge un peu le temps de delay entre deux sauts du même mur, c'est un peu abusé, remets comme c'était »*. Retour à la valeur d'origine — la baisse de la 2ᵉ passe est annulée | ⚠️ À CALIBRER |
| 2026-08-24 | `Slide_SlopeSpeedTarget` (§5) | — | **`3500`** | **Playtest J17** : *« si une slope est trop longue la speed est bcp trop forte, j'atteins 5000+ juste en glissant […] au-delà de 3500 ça fait tendu »*. **Clé neuve** : amortit l'accélération de pente en exponentielle inversée, la vitesse tend vers 3500 sans jamais la dépasser. ⚠️ Vit sur `BPC_Slide` en `Instance Editable`, pas dans le DataAsset (encadré §5) | ⚠️ À CALIBRER |
| — | — | — | — | *(à remplir au prochain playtest)* | — |
| 2026-08-24 | `AimLeadFactor` Grunt (§13) | `0.45` | **`2.0`** | **Demande de Louis (J17)** : *« fais en sorte que le Grunt prédise la position où tu vas pour dash correctement dans ta trajectoire, pour le rendre un peu plus fort »*. `ComputeAim` prédisait **déjà**, mais son horizon de temps est `distance / ChargeSpeed` = **0.25 s**, alors que le délai réel avant contact est `AttackWindupTime (0.32) + trajet (0.21)` = **0.525 s** : il ignorait le télégraphe. Ratio d'interception exacte = **2.10**. À `2.0` il vise 750/1150/1500 uu devant un joueur à 1500/2300/3000 uu/s, contre un déplacement réel de 788/1208/1576 — **~5 % sous l'interception parfaite** | ⚠️ À CALIBRER |
| 2026-08-24 | Tank : `MoveSpeed` · `AttackRange` · `AttackWindupTime` (§13) | `150` · `350` · `0.8` | **`350` · `150` · `1.2`** | **1ᵉʳ playtest du Tank par Louis**, trois défauts, trois causes distinctes. (1) *« il faut qu'il se déplace au moins deux fois plus vite »* → `MoveSpeed` **×2.3**. (2) *« plein d'animations cancel, ça se lance puis se cancel au milieu de nulle part »* → `A_Tank_SlamWindup` dure **1.200 s mesurées** contre `AttackWindupTime` = 0.8 : le clip était **coupé à 67 %**. Durées désormais calées sur les clips mesurés (Slam 0.467, Stagger 0.800). (3) *« je ne prends aucun dommage »* → l'AoE du slam vaut `CapsuleRadius + 55` = **150 uu**, mais il armait à **350** : il frappait dans le vide. **Prouvé en PIE après correction : 100 → 0 PV par paliers de 30.** ⚠️ Effet de bord : `A_Tank_Walk` implique 136 uu/s au sol, donc à 350 les pieds patinent **×2.6** | ⚠️ À CALIBRER |
| 2026-08-24 | Tank : `AttackRange` (§13) + `Tank_ShockwaveMaxRadius` · `_ExpandTime` · `_LaunchHorizontal` · `_LaunchVertical` (clés neuves) | `150` · — · — · — · — | **`400`** · **`400`** uu · **`0.35`** s · **`0`** · **`0`** | **J17quater — arbitrage de Louis : « l'onde de choc est du GAMEPLAY, pas un décor », et « le Tank frappe de plus loin ».** Les dégâts du slam ne viennent plus du `SphereTrace` de `TickAttack` mais de `BP_TankShockwave`, spawné **au début du windup** et qui frappe quand son front atteint le joueur. `AttackRange` doit **égaler** `MaxRadius` : c'est la seule valeur qui ne fait ni armer trop tard, ni frapper dans le vide. `ExpandTime 0.35` place la fin de l'expansion **sous** `attackDuration` (0.467). Les deux `Launch*` sont **câblés et laissés à 0** — projeter le joueur lui retire le contrôle, et `SPEC_ENEMIES §6` ne demande que dégâts + −60 % de vitesse. ⚠️ **Non joué** — à valider manette en main, notamment le fait que le Tank se **fige désormais à 400 uu** au lieu de 150 | ⚠️ À CALIBRER |
| 2026-08-24 | Tank : `AttackRange` · `Damage` (§13) + `Tank_ShockwaveForwardOffset` (clé neuve) · `_MaxRadius` · `_LaunchHorizontal` · `_LaunchVertical` | `400` · `30` · — · `400` · `0` · `0` | **`700`** · **`80`** · **`250`** uu · **`550`** uu · **`1200`** uu/s · **`500`** uu/s | **J17quinquies — Louis a JOUÉ l'onde de choc et a donné cinq corrections.** *« il tape pas devant lui mais sur lui »* → l'épicentre passe de `GetActorLocation()` à `GetActorLocation() + Forward × 250`, toujours projeté au sol (`− capsuleHalfHeight`), **figé au spawn** : la zone est décidée à l'avance, donc esquivable. L'**anneau visuel et la zone de dégâts ne peuvent pas diverger** — ils lisent tous deux la transform de l'acteur `BP_TankShockwave`, c'est le décalage du **spawn** qui les déplace ensemble. *« l'onde devrait mettre plus de dégât genre 80 »* → `attackDamage 30 → 80` (⚠️ joueur à 100 PV). *« une explosion en son centre qui propulse le joueur »* → `Launch*` activés, direction **radiale horizontale** `Normalize(Player − Épicentre)` avec `Z = 0`, repli sur le `ForwardVector` si le joueur est pile au centre, `bXYOverride`/`bZOverride` passés à **true**. *« une bien plus grosse onde »* → `MaxRadius 400 → 550`, front à `550/0.35` = **1571 uu/s**, toujours sous le sprint du joueur. *« il peut attaquer de loin, il a des grands bras »* → `AttackRange 400 → 700`, cohérent avec la portée réelle `250 + 550 = 800`. ⚠️ **Effet de bord assumé : le Tank se fige désormais à 7 m.** **Non joué** | ⚠️ À CALIBRER |
| 2026-08-24 | `Tank_WalkStrideSpeed` (§13) | *(clé neuve)* | **`136`** uu/s | **J17ter** — paie l'effet de bord de la ligne précédente. `A_Tank_Walk` et `A_Tank_Idle` sont branchés dans `ABP_Enemy` sous un sélecteur `ArchetypeIndex == 2`, et le `PlayRate` du cycle de marche est **calculé** (`Speed / 136`) au lieu d'être figé : à `MoveSpeed = 350` il vaut **2.574** tout seul, et il suivra `MoveSpeed` si Louis le retouche. Littéral de pin, comme le seuil `10.0` du fond de cascade du même graphe. **Non joué** — reste à juger si un cycle lourd lu à `2.574×` trottine | ⚠️ À CALIBRER |
