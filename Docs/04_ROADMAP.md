# 04 — ROADMAP

> **Budget : 4 semaines × ~20 h = ~80 h.** Jour = **~3 h de travail effectif**.
> Coche les cases au fur et à mesure. Un jour non terminé se reporte, il ne se supprime pas :
> c'est le **scope** qui se réduit (`Docs/03_SCOPE_LOCK.md §6`), jamais la qualité du core.

**Démarrage : 2026-08-18.**

Légende : `[ ]` à faire · `[~]` en cours · `[x]` fait · `[!]` bloqué · `[-]` coupé du scope

---

## SEMAINE 0 — Setup (fait)

- [x] Projet UE 5.8 créé, template First Person
- [x] Structure de dossiers `Content/OVERDRIVE/`
- [x] Documentation complète `Docs/`
- [x] Règles agents `CLAUDE.md` + `.claude/`
- [x] Nettoyage du template (voir J1)
- [x] Dépôt git initialisé + premier commit

---

## SEMAINE 1 — MOVEMENT PROTOTYPE

> **Objectif** : un graybox où on peut se déplacer 10 minutes sans s'ennuyer.
> **Critère DONE** : le mouvement est déjà fun **sans aucun ennemi**.

### J1 — Fondations ✅ (2026-08-18, cf. `Docs/Journal/2026-08-18_J1_Fondations.md`)
- [x] Supprimer `Content/FirstPerson`, `Content/Characters`, `Content/LevelPrototyping` (garder `Input/` et les matériaux de grid le temps du blockout)
      → `LevelPrototyping/Materials|Textures|Meshes` conservés, seul `Interactable/` supprimé.
      **D1 validée par Louis le 2026-08-18**, **exécutée le 2026-08-19 après le J4** : les 16 assets
      restants de `LevelPrototyping/` sont supprimés. `Content/` ne contient plus que `OVERDRIVE/`.
      → `Content/Input/` **supprimé au J2** (9 assets : 4 `IA_*`, 2 `IMC_*`, 3 assets tactiles) :
      doublons de nom avec `OVERDRIVE/Player/Input/`, l'éditeur se liait au mauvais asset.
      Zéro référence entrante. Cf. journal J2 D9.
- [x] Créer `GM_Overdrive`, `GS_Overdrive`, `PC_Overdrive`, `GI_Overdrive`, `PS_Overdrive`
- [x] Créer `BP_PlayerCharacter` (capsule, caméra, bras FP placeholder)
- [x] Configurer les canaux de collision et presets (`Docs/06_CONVENTIONS.md §7`)
- [x] Créer tous les Enums (`Docs/08_DATA_SCHEMAS.md §1`)
      → Assets créés par outil, **entrées saisies à la main par Louis** : aucun outil
      (52 toolsets MCP + API Python UE) ne sait écrire les entrées d'un `UserDefinedEnum`.
      `E_MovementState` / `E_HeatState` / `E_Rank` au J1, **les 10 autres au J2**.
      **Les 13 sont complets et conformes à `08_DATA_SCHEMAS §1`** (vérifié entrée par entrée)
- [x] Créer `IMC_Gameplay` + toutes les `IA_*` (`Docs/09_INPUT.md`)
- [x] Créer `L_Sandbox_Movement` vide avec un sol de 20000 uu
- [x] Réglages projet : DefaultMap, GameMode, gravité, `MaxStepHeight`
      → `Gravity` et `MaxStepHeight` sont des réglages du **CMC** de `BP_PlayerCharacter`
      (`Gravity` = multiplicateur `×G`), pas des réglages projet
- [x] **Ne pas toucher aux réglages de rendu** — Lumen et VSM restent actifs (`Docs/11_ARBITRAGES.md D2`)

### J2 — Vitesse & sprint  *(commencé le 2026-08-18)*
- [x] `PDA_MovementData` + `DA_Movement_Default` (toutes les valeurs de `Docs/07_TUNING.md`)
      → 70 propriétés `Instance Editable`, miroir de `07_TUNING §2–§10`.
      `MaxHealth` exclu volontairement : il appartient à `BPC_Health` (`05_ARCHITECTURE`)
- [x] `BPC_MovementState` : machine à états, vitesse interne, momentum, décroissance
      → 34 variables, 6 dispatchers, 24 fonctions, boucle de Tick complète
      (grounded → **résolution d'état** → cap → grace → décroissance → pilotage CMC →
      hard clamp → broadcast → debug), `CacheTuning` au `BeginPlay`,
      `AddTickPrerequisiteComponent(CMC)`.
      → Machine à états : table `§1.3` complète en `Switch on E_MovementState` imbriqué,
      `RequestState` / `CanEnterState` / `GetCurrentState` / `ResolveState`.
      Les 6 éléments typés enum ont été **créés à la main par Louis** (aucun outil MCP ne
      sait le faire, cf. journal J2).
      → La décroissance est gardée par l'état `{Idle, Walking, Sprinting}` (`IsDecayAllowedState`)
- [x] Sprint — rampe `Speed_Walk → Speed_SprintCap` en `Sprint_TimeToMax` (`FInterpTo Constant`),
      garde `Sprint_RequiresForwardInput`, cap figé en l'air (`SPEC_MOVEMENT §3`)
- [x] Overlay debug à l'écran : état, vitesse, cap, grace, sol, dernier gain, état du CMC
- [x] Câblage input `BP_PlayerCharacter` (hors J2 à l'origine, mais rien n'est testable sans) :
      `IA_Move`, `IA_Look`, `IA_Walk`, `IA_DebugToggle` + `AddMappingContext` au `BeginPlay`
- [x] **Test** : le sprint plafonne bien à `Speed_SprintCap`
      → validé par Louis le 2026-08-19 : marche 1000, sprint 1500, **sans à-coup**,
      pas de sprint en marche arrière, cap qui redescend au relâchement. Aucune valeur retunée.

> **Prérequis enums : levé.** Les **13 enums** de `08_DATA_SCHEMAS §1` sont remplis et vérifiés
> entrée par entrée (les 10 derniers saisis par Louis au J2). Plus rien ne bloque côté données
> jusqu'aux Structs du J10.

### J3 — Saut & air control  *(implémenté le 2026-08-19, cf. `Docs/Journal/2026-08-19_J3_JumpAirStrafe.md`)*
- [x] Jump + coyote time + jump buffer
      → `TryJump` / `DoJump` / `HandleLanded` / `UpdateJumpTimers` dans `BPC_MovementState`.
      `Set Velocity` + `SetMovementMode(Falling)`, jamais `Launch Character` (`SPEC_MOVEMENT §15`).
      `CanEnterState` : **`Falling → Jumping` passe de refusé à autorisé** — c'est l'exception
      « sauf coyote time » de la note ⁴ de `SPEC_MOVEMENT §1.3`. Le garde-fou anti-double-saut
      reste `bJumpConsumed`, pas la table d'états.
- [x] Air strafing (modèle Quake, `Docs/Specs/SPEC_MOVEMENT.md §7`)
      → `ApplyAirStrafe(DeltaSeconds)`, inséré à l'**étape 7 du Tick** entre `DriveCMC` et
      `ClampToHardCap`. `Tune_AirStrafeGainAngleCos` = `cos(90 + GainAngleMax)` précalculé au
      `BeginPlay` (vérifié en PIE : **−0.7071** = cos 135°).
- [x] Conservation de la vitesse à l'atterrissage
      → `SpeedRetention_Landing` appliqué **explicitement** sur `Velocity.XY` dans `HandleLanded`,
      + `StartGrace(MomentumDecay_GraceTime)` pour que la décroissance ne mange pas le momentum
      dans la frame qui suit le contact (**décision D13**).
- [x] **Test** : gagner de la vitesse en strafant en l'air est perceptible et apprenable
      → **validé par Louis le 2026-08-19** au 3ᵉ playtest : « le straf me paraît correct ».
      A demandé 3 correctifs : le gain était effacé chaque frame (`DriveCMC` avant l'air strafe),
      les constantes étaient à l'échelle de Quake et non de la nôtre, et surtout le **modèle** était
      le mauvais — Quake 1/CPMA (touche latérale seule) au lieu de **Quake 3** (diagonale + souris).
      `AirStrafe_WishSpeedCap = Speed_SprintCap` : **première valeur `VALIDÉ` du projet.**
- [x] **Bonus** — le buffer de saut (`Jump_BufferTime`) était détruit par le CMC à chaque
      atterrissage (`SetPostLandedPhysics` remet `Velocity.Z` à 0). Sorti d'`OnLanded` vers
      `ConsumeBufferedJump()` dans le Tick. Le bunny hop du J7 en dépendait.

> **Le J3 a coûté 3 régressions**, toutes dues à un outil qui échoue en silence.
> D'où `Docs/12_PIEGES_OUTILLAGE.md` (registre des pièges, **obligatoire** — R9) et la règle
> **R10** : on ne commite pas une feature de gameplay avant que Louis l'ait jouée.

> **Correctif hors J3 :** `ClampToHardCap` n'écrivait que la variable `HorizontalSpeed`, jamais la
> vélocité du CMC — le `Speed_HardCap` n'était donc **jamais** appliqué. Corrigé au J3, avant que
> l'air strafe ne devienne la première mécanique capable de dépasser le cap.

### J4 — Slide  *(implémenté le 2026-08-19, cf. `Docs/Journal/2026-08-19_J4_Slide.md`)*
- [x] `BPC_Slide` : entrée, resize capsule, `CanUncrouch()`, friction, boost, pentes, timer
      → composant **autonome** : 30 variables, 15 fonctions, aucune modification de `BPC_MovementState`.
      Tick inséré **avant** lui par `AddTickPrerequisiteComponent` depuis son propre `BeginPlay` (**D22**),
      ce qui satisfait la règle du J3 (`12_PIEGES_OUTILLAGE §6.1`) sans toucher au code validé.
      → resize capsule = **`Crouch()` / `UnCrouch()` du CMC** (D21) ; `CanUncrouch()` s'appuie sur le test
      d'encroachment que le moteur fait déjà (**D17**) ; friction appliquée **par nous** en décroissance
      exponentielle, `CMC.GroundFriction = 0` pendant le slide (**D18**) ; bonus de pente **mis à l'échelle
      par `SlopeDot`**, friction suspendue en descente (**D19**).
      → **Vérifié en PIE** : composant instancié, `CacheTuning` a lu les 13 valeurs correctes,
      `CrouchedHalfHeight = 44`, `MaxWalkSpeedCrouched = 6000`, **et le composant tick**.
- [x] Enchaînements `Sprint → Slide` et `Sprint → Slide → Jump`
      → `IA_Slide` (`Ctrl`) câblé en `Started` / `Completed` vers `SetSlideInput`, avec **détection de front**.
      Le saut pendant un slide n'est **jamais refusé** (**D20**). Slide d'atterrissage réparé : le buffer
      est retenté chaque frame au lieu d'être consommé une fois (`12_PIEGES_OUTILLAGE §6.7`).
      → **Correctif après le 1ᵉʳ playtest** : `Ctrl` ne déclenchait **jamais** rien — un nœud `Get` pure
      était évalué *après* le `Set` qui l'écrasait, rendant la détection de front toujours fausse
      (`12_PIEGES_OUTILLAGE §2.3b`). Au passage, `write_graph_dsl` avait empilé **80 nœuds orphelins**
      sur deux graphes de **fonction**, ce que le registre disait impossible (`§2.2b`) — purgés, audit
      des 3 Blueprints propre.
      → **D23** : le slide ne dépend plus du sprint. `Idle → Sliding` et `Walking → Sliding` ouverts dans
      `CanEnterState` (62 autres transitions inchangées, vérifiées par diff). La **vitesse est la seule
      garde** ; sous `Slide_MinEntrySpeed` on fait un **crouch simple**.
      → **D24, refonte après le 2ᵉ playtest** : « trop grand boost sans aucun effort, 0 difficulté ».
      **Le slide ne crée plus de vitesse sur le plat, il la conserve** — `Slide_EntryBoost` 400 → **0**,
      conservation stricte pendant `Slide_HoldTime` (1 s) puis décroissance. La vitesse ne vient que
      des **pentes**, par accélération **vectorielle vers l'aval** mise à l'échelle par `sin(pente)` :
      on glisse d'une rampe à l'arrêt sans presser l'avant. Rejoindre une pente réarme la fenêtre.
      `MaxWalkSpeedCrouched` réécrit chaque frame à la vitesse courante → **impossible d'accélérer
      accroupi**, et **virage à 180° à vitesse constante** (la vraie valeur de la mécanique).
      → **D26, 3ᵉ passe** : le virage ne passe plus par `MaxAcceleration` (1.25 s pour un demi-tour à
      2500 uu/s — d'où le patinage) mais par une **rotation angulaire du vecteur vitesse** vers le
      regard, à `Slide_TurnRate` = 720 °/s → **demi-tour en 0.25 s, norme conservée**.
      Au passage : `BPC_Slide` n'avait **aucun prérequis de tick sur le CMC**, l'ordre
      `CMC → Slide → MovementState` n'était donc pas garanti. Corrigé.
      → **D25 — on court par défaut, `Maj` fait marcher.** Inversion dans
      `BP_PlayerCharacter.SetWalkInput` + init au `BeginPlay` (sinon on marche jusqu'au 1ᵉʳ appui).
      `IA_Walk` porte un nom devenu trompeur : renommage en `IA_Walk` **à valider par Louis**.
      → **D27, 4ᵉ passe** : « ça decay trop vite ». Le vrai problème était un **softlock** —
      `MaxWalkSpeedCrouched` piloté à 0 hors slide bloquait totalement le joueur coincé sous un
      plafond bas. Plancher à `Speed_Walk` quand `bForcedSlide`. Retune :
      `Slide_Friction` 0.4 → **0.15**, `Slide_MaxDuration` 1.2 → **3.0** → un slide à 1500 uu/s
      couvre ~3500 uu, le tunnel de la zone B en fait 4000.
      → **5ᵉ passe** : `GetFloorNormal` **ratait le sol dès 30°** — portée calibrée sur la capsule
      accroupie (94 uu) alors que sous le centre d'une capsule sur pente le sol est à 102 uu à 45°.
      La normale retombait sur `(0,0,1)` : **aucune pente n'existait**, ni accélération en descente ni
      freinage en montée. Portée → `CapsuleHalfHeight + MaxStepHeight` = 138 uu (`12_PIEGES §6.8`).
      → **D28** : `IsCeilingBlocked()` — **pas de saut** quand un plafond bas bloque le dé-crouch.
      → **D29** : `CrouchStep` — accroupi sans slider, l'accélération de pente s'applique quand même
      et `TryStartSlide` est retenté chaque frame. **On ne peut plus jamais être figé sur une pente.**
- [x] **Zone de test pentes + plafond bas dans le sandbox** — *fait en amont le 2026-08-19*
      → Zone B (tunnel 4000 × 1000, intérieur **130 uu**) et Zone C (rampes 15/30/45°, pente 1600 uu,
      chacune vers un plateau). Géométrie vérifiée par trace physique. Détail : `SPEC_MOVEMENT §13.2`.
- [x] **Test** : le slide donne envie d'être enchaîné, jamais subi
      → **validé par Louis le 2026-08-19** au 5ᵉ playtest : « tout me paraît bon ».
      Le modèle a été refondu **deux fois** en cours de journée sur son retour manche en main :
      d'abord « trop grand boost sans aucun effort, 0 difficulté » (→ `D24`, le slide conserve
      au lieu de créer), puis « je glisse sur le sol, pas de demi-tour serré » (→ `D26`, virage
      angulaire). C'est exactement la boucle `10_DEFINITION_OF_DONE §2`.
- [x] **Après le J4** : supprimer `Content/LevelPrototyping/` (décision D1, validée le 2026-08-18)
      → **exécutée le 2026-08-19.** Référenceurs revérifiés **un par un juste avant** la suppression
      (et non sur la foi de l'audit de la veille) : 16 assets, **zéro référence externe**, uniquement
      des renvois internes entre matériaux et meshes du dossier.
      `Content/` ne contient plus que `OVERDRIVE/` — conforme à **R6**.
      Vérifié en PIE après coup : le sandbox charge sans une seule référence manquante.
- [x] **Renommage `IA_Sprint` → `IA_Walk`** (le nom mentait depuis `D25`)
      → `IMC_Gameplay` a suivi tout seul. **L'event node a dû être recréé** : sa classe générée
      restait `EnhancedInputActionIA_Sprint` même après le renommage de l'asset.
      Fonction `BP_PlayerCharacter.SetSprintInput` → **`SetWalkInput`** (pas d'outil de renommage :
      nouvelle fonction, 3 sites d'appel recâblés, ancienne supprimée).

> **Dette du J3 levée en amont** : la garde de décroissance sur l'état (`IsDecayAllowedState`) était
> annoncée manquante par le journal J2 — elle existait déjà et fonctionne. Note corrigée.
> Rien à rebrancher. En revanche `BPC_Slide` écrit `Velocity` : il doit s'exécuter **avant**
> `DriveCMC` dans le Tick (`SPEC_MOVEMENT §7.4`, `12_PIEGES_OUTILLAGE §6.1`).

### J5 — Dash  *(implémenté le 2026-08-19, cf. `Docs/Journal/2026-08-19_J5_Dash.md`)*
- [x] `BPC_Dash` : direction 360°, charges, cooldown, conservation de vitesse
      → composant **autonome** : 32 variables, 15 fonctions, `EventGraph` de 8 nœuds, 1 dispatcher
      (`OnDashPerformed`). Zéro modification du Tick de `BPC_MovementState`, comme `BPC_Slide` (D22).
      → **D32 — il tick APRÈS `BPC_MovementState`**, l'inverse du slide : le dash doit avoir le dernier
      mot sur la vélocité. Il écrit lui-même `MaxWalkSpeed`, donc ni `ApplyAirStrafe` ni `ClampToHardCap`
      ni `DriveCMC` ne peuvent le contredire — c'est ce qui implémente « air strafe pendant dash :
      désactivé » (`SPEC_MOVEMENT §11`) **sans toucher au code validé du J3**.
      → **D30 — le dash conserve la norme, il ne la crée pas.** On voyage à 5625 uu/s pendant 0.16 s,
      mais on **ressort à sa vitesse d'entrée** (plancher `Dash_MinExitSpeed`). Le dash est une
      **réorientation 360° à vitesse conservée**, pas une source de vitesse (GDD §13).
      → **D31 — pas de `GravityScale`** : `DriveCMC` la réécrit chaque frame. L'apesanteur vient de la
      réécriture complète du vecteur vélocité. `Dash_GravityScale` passe **INACTIVE**.
- [x] Feedback provisoire (FOV kick + son placeholder)
      → `Dash_FOVKick` (+12°) appliqué sur `FirstPersonCamera`, ramené par `FInterpTo` sur la nouvelle
      clé **`Dash_FOVReturnSpeed`** (`07_TUNING §8`). Ligne `DASH` dans l'overlay `F3`.
      → **son : câblé, asset manquant.** Variable `DashSFX` (`Instance Editable`, `SoundBase`), vide.
      `PlaySound2D` ignore un son nul. Louis n'a qu'à déposer un asset dessus.
- [x] **Dette J4 levée** : `Dashing → Sliding` passe à **refusé** dans `CanEnterState`
      (1 cellule sur 64, les 63 autres vérifiées inchangées). Corrige une **contradiction** entre la
      table `SPEC_MOVEMENT §1.3` (qui disait `oui`) et `§11` (qui dit « refusé »). La bufferisation
      demandée n'a besoin d'aucun code : `UpdateLandingBuffer` retente déjà `TryStartSlide` chaque frame.
- [x] **`Jump pendant Dash`** (`SPEC_MOVEMENT §11`) : `TryJump` teste `CurrentState != Dashing` et
      bufferise. Ajouté **en insertion de nœuds** (3 nœuds, 2 recâblages), sans réécrire la fonction.
- [x] **Refonte après le 1ᵉʳ playtest** — « l'effet est bon, la vitesse est parfaite », deux correctifs :
      → **D37 — le dash suit le regard, point.** L'input `ZQSD` n'oriente plus rien et le Z-lock au sol
      saute : on se propulse exactement là où on vise, ciel compris. `Dash_ZLockOnGround` → **INACTIVE**.
      → **D38 — le slide ne récupérait plus jamais sa vraie vitesse.** `StartDash` lisait
      `MovementState.HorizontalSpeed`, calculée au tick **précédent** (le dash tick après, D32) : en
      enchaînant slide et dash on restait **bloqué à 5625 uu/s en permanence**. Lecture directe de
      `CMC.Velocity`, et le slide **reprend** à la sortie avec une fenêtre `Slide_HoldTime` neuve sur la
      vitesse restaurée — le dash **prolonge** le slide sans lui transmettre la vitesse de dash.
      → **D39, 3ᵉ passe** : « je peux spam dash en étant crouch et je vais à 5625 constamment ».
      D38 corrigeait ce que le dash *mémorise*, pas ce que le slide *observe*. Écrire `CMC.Velocity`
      la **publie** : `BPC_Slide` ticke avant le dash et, dans `CrouchStep` (friction 0.6/s) comme dans
      `SlideStep` (fenêtre qui se réarme à chaque accélération), il **lisait 5625 et le réécrivait**.
      `UpdateSlidePhysics` devient un `switch` sur `CurrentState` dont le pin **`Dashing` n'est
      connecté à rien**. Règle générale en `12_PIEGES §6.13`, à appliquer au wall ride (J6).
      → **D40, 4ᵉ passe — le bug n'était pas dans le dash.** « Je peux spam dash et **revenir** à max
      speed » : c'est le plafond qui restait haut, pas la vélocité. `ApplyMomentumDecay` écrivait la
      **variable** `HorizontalSpeed`, que `ClampToHardCap` **recalcule depuis la vélocité réelle deux
      étapes plus loin dans le même Tick**. La décroissance de momentum était donc **morte depuis le
      J2**, et `DriveCMC` (`MaxWalkSpeed = max(HorizontalSpeed, cap)`) faisait que le CMC ne freinait
      jamais : toute vitesse excédentaire était définitive. Invisible tant que rien ne poussait
      durablement au-dessus du sprint cap — **le dash n'a pas créé le bug, il l'a révélé.**
      La décroissance met désormais la **vélocité** à l'échelle. `12_PIEGES §6.14`.
      ⚠️ `MomentumDecayRate` (400 uu/s²) n'a **jamais rien piloté** : à retuner en priorité.
      → **D41, 5ᵉ passe** : « ce n'est plus un dash mais un boost ». **Mesuré** cette fois, via un
      déclencheur headless (`F4 → IA_Dash` temporaire dans `IMC_Debug`) : `entry = exit = 2246`, le
      dash **restaure exactement** la vitesse d'avant, il était innocent. Le coupable est le
      **réarmement de la fenêtre** : tout redémarrage de slide pose `HoldRemaining = Slide_HoldTime`,
      et `Dash_Cooldown` (1.4 s) à peine plus long que `Slide_HoldTime` (1.0 s) supprimait toute
      décroissance. Le dash **sauvegarde et restitue** désormais la fenêtre : il est **neutre en temps**.
      Au passage, `ResumeSlideIfNeeded` était morte depuis D38 (**piège 2.3b**, un `Set` avant un `if`
      qui lit la même variable) — corrigée, et le contrôle correspondant ajouté au registre (2.3c).
      → **D42, 6ᵉ passe — erreur d'architecture corrigée.** Le dash **coupait** le slide (`EndSlide`)
      puis tentait de le reconstruire ; D38/D39/D41 ne faisaient que réparer les dégâts de ce cycle.
      Le dash est désormais une **parenthèse** : le slide est **gelé** (`bIsSliding` reste `true`,
      `HoldRemaining`/`SlideTimer` n'avancent pas, capsule et frictions intactes) et l'état lui est
      simplement **rendu** en sortie. `CanEnterState[Dashing][Sliding]` repasse à `true` — c'est le
      canal de restitution ; le garde-fou anti-nouveau-slide est structurel (`bIsSliding` reste vrai).
      `DashStep` écrit aussi `MaxWalkSpeedCrouched` (piège 6.6). **Code mort supprimé** : `AbortSlide`,
      `ResumeSlideIfNeeded` et 2 variables → 33 variables / 14 fonctions, plus simple qu'au playtest n°2.
- [x] **Test** : le dash sert à corriger une trajectoire, pas à aller vite
      → **validé par Louis le 2026-08-19** au 7ᵉ playtest : « tout fonctionne correctement ».
      Le modèle a été refondu **six fois** sur son retour manche en main — direction (D37), vitesse
      mémorisée (D38), gel du slide (D39), décroissance de momentum ressuscitée (D40), fenêtre
      restituée (D41), puis **suppression pure et simple de l'interruption du slide (D42)**.
      Les cinq premières passes réparaient les dégâts d'une coupure qui n'avait pas lieu d'être.

### J6 — Wall ride  *(implémenté le 2026-08-19, cf. `Docs/Journal/2026-08-19_J6_WallRide.md`)*
- [x] `BPC_WallRide` : détection, accroche, maintien, wall jump, cooldown same-wall
      → composant **autonome** : 45 variables, 21 fonctions, `EventGraph` de 8 nœuds, 1 dispatcher
      (`OnWallRideStarted`). Zéro modification du Tick de `BPC_MovementState`, comme `BPC_Slide` (D22)
      et `BPC_Dash` (D32).
      → **Il tick APRÈS `BPC_MovementState`** (patron `BPC_Dash`, pas patron `BPC_Slide`) : il pilote
      la vélocité intégralement, il doit avoir le dernier mot. C'est ce qui implémente « air strafe
      pendant wall ride : désactivé » (`SPEC_MOVEMENT §11`) **sans toucher au code validé du J3**.
      → Les 4 règles de la passation J5 sont respectées : tick en dernier, lecture de `CMC.Velocity`
      jamais de `MovementState.HorizontalSpeed` (piège 6.12), `BPC_Slide.UpdateSlidePhysics` gelée
      pendant `WallRiding` (piège 6.13), et **le wall ride ne coupe rien** (D42).
      → **`CanEnterState` n'a pas été touchée.** Les 8 cellules de la ligne/colonne `WallRiding`
      étaient **déjà** conformes à `SPEC_MOVEMENT §1.3` (vérifiées une par une). Le garde-fou de
      « Wall ride pendant Dash : refusé » (§11) est **structurel** — la détection ne tourne pas quand
      `CurrentState == Dashing` — exactement la leçon de **D42**.
      → **D43** — détection par **accumulateur dans le Tick** au lieu du `Timer` de la spec.
      → **D45** — nouvelle condition de sortie : **contact du sol**. En `MOVE_Flying` le CMC ne
      détecte pas l'atterrissage ; sans ça le joueur rase le sol en volant jusqu'à la fin des 2 s.
      → **D46** — `WallRide_CameraTilt` **non câblé** : le roulis caméra est du juice, il est déjà
      planifié au J14. Le J6 livre la mécanique, pas son habillage (R4).
- [x] Object type `WallRideSurface` + un mur de test
      → l'object type `ECC_GameTraceChannel2` et le profil `OD_WallRideSurface` existaient depuis le
      J1. Les 9 murs des zones E et F les portent, **vérifié par requête physique** (`ObjectTypeQuery8`).
- [x] Zone sandbox : 2 murs opposés, 3 murs en escalier
      → **Zone E** — 3 couloirs de 6000 uu (X −7000 → −1000), murs de 800 uu de haut, aux 3 écartements
      de `07_TUNING §17` : **600 / 1000 / 1400 uu** (Y = 2500 / 0 / −2500).
      → **Zone F** — 3 murs alternés de 1500 uu, bases en escalier **Z 0 / 150 / 300**, couloir de
      1400 uu (Y = −6000), trous de 400 uu entre les murs.
      → Géométrie **vérifiée par trace physique** sur les 6 faces intérieures + les 3 bases.
      Détail : `SPEC_MOVEMENT §13.2`.
- [x] **Vérifié en PIE, sans Louis** — les 20 valeurs de tuning cachées correspondent au DataAsset,
      le composant tick, et **un wall ride complet a été mesuré** : `entrySpeed 2517.9` →
      `rideSpeed 2417.5` après 2 s, soit exactement `2517.9 × 0.98²`. Sorties `Duration`, `NoWall`
      et `Grounded` déclenchées et distinguées. Le saut normal **ne régresse pas** malgré
      l'insertion de `TryWallJump` devant lui dans la chaîne d'input.
- [x] **Test** : enchaîner 3 murs consécutivement est possible et satisfaisant
      → **validé par Louis le 2026-08-19** au 2ᵉ playtest : « le game feel sur les murs est nickel,
      c'est exactement ce que je voulais », « le tilt est good », « le dash ne fait pas bugger la
      vitesse », « la poussée à l'opposé fonctionne pour le décrochage ».
      → Le 1ᵉʳ playtest n'a produit **aucun bug** : cinq retours, tous sur le **modèle**. Le wall ride
      faisait exactement ce que la spec décrivait — et la spec décrivait la mauvaise chose. Une seule
      passe de refonte (**D47–D49**) a suffi, contre **six** au J5 et **cinq** au J4.
      → **Écartement de référence tranché : 1000 uu** (couloir E2). Reporté dans `07_TUNING §17`.
- [x] **Refonte après le 1ᵉʳ playtest** — le mur devient un **sol vertical** :
      → **D47** — accroche **illimitée**, **à l'horizontale**, à **vitesse strictement constante**.
      4 clés (`MaxDuration` 2→**0**, `GravityScale` 0.25→**0**, `UpwardBoost` 250→**0**,
      `SpeedRetention` 0.98→**1.0**) et 2 corrections de graphe. Le modèle d'origine **punissait** le
      joueur d'être resté sur le mur : il descendait, ralentissait, et était éjecté au bout de 2 s.
      Mesuré après coup : `entrySpeed = rideSpeed` **au dix-millième**, 5800 uu parcourus sans toucher
      le sol.
      → **D48** — le wall jump part **dans la direction du regard** (norme conservée, direction libre —
      même principe que D37 pour le dash), et il monte enfin plus haut qu'un saut normal :
      `WallJump_ZVelocity` valait **800** contre `Jump_ZVelocity` = **900**. C'était ça, « le saut du
      mur est trop faible ». → **1200**. `AwayVelocity` 700 → **1000**.
      → **D49** — **D46 annulée le jour même** : le roulis caméra est câblé. Ce n'était pas du juice,
      c'était de la **lisibilité** — collé au mur sans inclinaison, on ne voit pas où on va. Posé dans
      la `ControlRotation` (seule voie : `bUsePawnControlRotation` écrase tout `SetRelativeRotation`
      sur la caméra). Vérifié : valeur calculée `0.3699` → roulis réel de la caméra `0.3703`.
      → **Anti-héritage de la vitesse de dash** (demandé explicitement par Louis) : 3 garde-fous, dont
      **`AddTickPrerequisiteComponent(BPC_Dash)`** qui supprime la seule faille théorique — les deux
      composants avaient `MovementState` comme prérequis, leur **ordre relatif était indéterminé**.

### J7 — Bunny hop & intégration  *(implémenté le 2026-08-19, cf. `Docs/Journal/2026-08-19_J7_BunnyHop.md`)*
- [x] **Parcours sandbox complet enchaînant les 7 mécaniques** — *fait en premier, avant le code*
      → **Zone K** (`SPEC_MOVEMENT §13.2`), 10 acteurs : rampe d'accès 30° → plateau → rampe de slide
      30° → deck → **gap de 1200** → virage → couloir → **gap de 1800** → wall ride → wall jump →
      atterrissage → retour au sol pour la ligne de hops. Géométrie **vérifiée par traces physiques**.
      → Le sol du sandbox étant un mesh plein, **le circuit est surélevé à `Z = 400`** : c'est la seule
      façon d'avoir de vrais trous. Tomber = 400 uu de chute, jamais bloquant.
      → Les deux gaps sont dimensionnés sur la portée d'un saut (`v × 0.765 s`) : 1200 exige ~1600 uu/s,
      1800 exige ~2400 uu/s **ou** un wall ride. **Le gap 1 est l'instrument du retune du momentum.**
      → Premiers murs de wall ride qui ne sont pas des cubes : 2 × `SM_Module_WallRide_1600` du kit
      livré le même jour — c'est ce qui a contourné le piège **§5.15**.
- [-] **Bunny hop — COUPÉ DU SCOPE le jour même (D52), après playtest**
      → **« ça rajoute trop de vitesse, je n'aime pas ; juste avant c'était vraiment bien »** (Louis).
      Le gain de vitesse reste l'affaire du **seul air strafe**. `BPC_MovementState` est revenu
      exactement à son état du J6 — 15 nœuds dans `DoJump`, 37 dans le Tick, 33 fonctions,
      61 variables, vérifié compteur par compteur. Les 4 clés `BHop_*` restent dans `07_TUNING §6`
      marquées `COUPÉ`, lues par aucun code.
      → **Ce n'est pas un échec technique** : la feature marchait et était mesurée (2000 → 2120 uu/s).
      C'est `10_DEFINITION_OF_DONE §2` appliqué — *pas fun → supprimer*. Même famille que **D24**
      (le slide qui donnait « trop de boost sans effort »).
      → Ce que la journée garde quand même : le bug d'**`AddSpeedGain`** (ci-dessous) et la
      discipline qui a rendu la suppression triviale — **aucune réécriture de code validé**, donc
      retirer 4 nœuds d'appel a suffi à défaire la feature.
      → *Détail de ce qui avait été construit, pour le jour où la question se reposerait :*
      **dans `BPC_MovementState`**, pas un composant autonome : c'est une modification de
      l'atterrissage et du saut, pas un pilote de vélocité (`SPEC_MOVEMENT §6.1`).
      → 4 fonctions (`CacheBHopTuning`, `TryBunnyHop`, `UpdateBHopChain`, `DrawBHopDebug`),
      8 variables, et **3 insertions de nœuds** — zéro réécriture de code validé.
      → **D50** — l'annulation de la perte d'atterrissage se fait par
      `max(PreLandSpeed, VitesseCourante) + Gain`, appliqué à la **vélocité du CMC** et non à la
      variable `HorizontalSpeed` (leçon `12_PIEGES §6.14`). Le `max` évite qu'un hop *réduise* la
      vitesse quand on arrive d'une pente.
      → **D51** — `BHop_FrictionSkip` reste **sans code** : l'anti-freinage de `DriveCMC` rend la
      friction inopérante au-dessus du cap, et `BPC_Slide` possède déjà `GroundFriction`.
      → **Vérifié en PIE, sans Louis** : `2000 uu/s → hop → 2120 au ré-atterrissage`, chaîne à 1,
      gain 120, source `"BunnyHop"`. Échafaudage (fenêtre à 60 s, `F5 → IA_Jump`) **restauré et
      revérifié clé par clé**.
      → ⚠️ **`AddSpeedGain` est inopérante** (elle n'écrit que `HorizontalSpeed`, jamais la vélocité) :
      même famille que D40. **Zéro appelant** dans le projet, donc sans effet aujourd'hui — à réparer
      avant les upgrades du J20.
- [x] Matrice d'interactions validée (`Docs/Specs/SPEC_MOVEMENT.md §11`)
      → validée **sur la base des playtests J4/J5/J6 + la manche du J7** : dash pendant slide (D42),
      slide pendant dash, slide d'atterrissage, jump pendant wall ride, dash pendant wall ride.
      Les 2 lignes qui concernaient le bunny hop sont **sans objet** depuis D52.
- [x] **Retune `MomentumDecayRate` / `MomentumDecay_GraceTime`** — *chantier n°1 du J7*
      → **`400 → 800` et `0.35 → 0.25`**, tranché par Louis. Sortie de wall ride à 2500 uu/s : la
      vitesse excédentaire dure **1.50 s au lieu de 2.85 s** (~3000 uu au lieu de ~5700).
      Vérifié en PIE que le composant lit bien les nouvelles valeurs au `BeginPlay`.
      → Répond au constat du J6 : « c'est un peu trop simple d'accumuler de la vitesse sans la perdre ».
- [x] **`AddSpeedGain` réparée** — elle n'écrivait que la variable `HorizontalSpeed`, jamais la
      vélocité : même bug que D40, inopérante depuis le J2. **Zéro appelant**, donc aucune régression
      possible — la mine est désamorcée avant les upgrades du J20. L'écriture DSL avait **empilé**
      l'ancienne version (42 nœuds au lieu de 14) : 13 nœuds morts purgés par accessibilité exec.
      Nouveau piège **`12_PIEGES §2.2c`** — un contrôle d'orphelins qui cherche des nœuds *totalement*
      déconnectés ne voit **jamais** une chaîne empilée, qui est reliée à elle-même.
- [x] Premier passage de tuning avec Louis
- [x] **🚦 GATE SEMAINE 1 — PASSÉE** (`Docs/10_DEFINITION_OF_DONE.md §3`)
      → **Test 1 ✅** (depuis le J3) et **Test 2 ✅** : « tout marche correctement ».
      Passée avec **6 mécaniques et non 7**, le bunny hop ayant été coupé sur le feeling.
      **La semaine 2 (combat) est débloquée.**

---

## SEMAINE 2 — COMBAT + JUICE

> **Objectif** : courir → tirer → headshot → melee → projeter un ennemi → dash → wall ride → continuer.

### J8 — Laser
- [x] `PDA_WeaponData` + `DA_Weapon_Laser`
- [x] `BPI_Damageable` (4 fonctions) + `S_DamageInfo` (8 champs) — assets créés à la main par Louis (5.16 / 5.17)
- [x] Canal de trace `Weapon` = `ECC_GameTraceChannel3` → **`TraceTypeQuery3`** (prouvé, cf. journal)
- [x] `BP_LaserWeapon` : `EventBeginPlay`, `TryFire`, `ResolveShot`, `ProcessHit`, `IsHeadshot`,
      `PlayFireFX`, `EndFireCooldown` — hitscan depuis la caméra sur `ControlRotation` brute,
      dégâts via `BPI_Damageable`, cooldown par `Set Timer by Event`
- [x] `BP_PlayerCharacter` : `WeaponSpring` (SpringArm, montage **provisoire**) + `ChildActor_Laser`,
      `IA_Fire` → `HandleFireInput` → `TryFire`, child actor mis en cache au `BeginPlay` (§13.11)
- [x] Cibles de test dans le sandbox — `BP_TargetDummy` (`Dev/Sandbox/`, cube 60 × 60 × 180, `MaxHealth`
      `Instance Editable`) et **7 instances placées** dans `L_Sandbox_Movement`, dossier `Sandbox/L_Targets` :
      2 sur la ligne droite d'approche, 2 sur le deck 1 de la zone K, 1 sur le deck 3a après le wall jump,
      2 dans le couloir de wall ride E2. Bases vérifiées **pile** sur leur surface (`get_actor_bounds`).
      → Elles **bloquent déjà le canal `Weapon`** (collision par défaut), donc la ligne de tir s'y arrête.
      → `BPI_Damageable` cochée à la main par Louis, puis les 3 graphes écrits par outil (J8sexies) :
      `EventBeginPlay` (`CurrentHealth = MaxHealth`), `ApplyDamage` (garde anti double-kill en première
      ligne, `Clamp`, `DestroyActor` à la mort, **sphère de debug `OD_Magenta_Player` au `HitLocation`**
      sinon), `IsAlive`, `GetHealthRatio` (`SafeDivide`, donc `MaxHealth = 0` renvoie 0 sans warning).
      5 clés `TargetDebug_*` en `Instance Editable` cat. `Debug` (`07_TUNING §16`), posées **sur les
      7 instances** et pas seulement sur le CDO (`12_PIEGES §5.34`).
      → **Prouvé en PIE** : `CurrentHealth = 100` au `BeginPlay` sur les 7 ; tir headless via `IMC_Debug`
      (recette `12_PIEGES §4.11`) → **100 → 66 → 32 → détruite**, soit 3 × `Laser_Damage_Body` = 34,
      et **un seul hit par tir**. Sphère d'impact confirmée à l'image.
- [x] **Correctif game feel (retour de Louis manche en main)** — *« le laser ne part pas du muzzle du
      pistolet si on se déplace, on a l'impression qu'il part depuis le vide, et le rayon disparaît
      trop vite »*. `PlayFireFX` **arme** désormais le faisceau (`BeamEnd`, `BeamTimeRemaining`) au
      lieu de le dessiner ; `UpdateBeam(DeltaSeconds)` — seul contenu d'un `EventTick` **dérogatoire
      et provisoire** — le redessine chaque frame depuis le muzzle **courant**, avec un alpha qui
      décroît. `LaserDebug_LineDuration` (0.06 s, ligne figée) **remplacée** par
      `LaserDebug_BeamDuration` = 0.12 s. Dérogation de Tick écrite dans `SPEC_COMBAT §2`,
      **à retirer au J14** avec `NS_LaserBeam`.
- [x] **Correctif game feel n°2 (retour de Louis manche en main, J8bis)** — *« il faut que quand on tire
      ça parte exactement du muzzle du canon puis ensuite il se détache pour rester en l'air là où on
      a tiré, je ne veux pas de duplication »*, *« un effet beaucoup plus glowy »*, *« qu'il reste
      encore un peu plus longtemps et fade un peu plus doucement »*. Relire le muzzle à **chaque**
      frame produisait un éventail de segments (3 vivants à la fois × 32 uu de déplacement par frame
      à 1900 uu/s) → **deux rayons divergents**. Correctif : nouvelle variable `BeamStart`, posée par
      `PlayFireFX` puis entretenue par `UpdateBeam` **uniquement pendant `LaserDebug_AttachTime`**
      (0.05 s), et **figée en espace monde ensuite** — accroche puis décrochage.
      `LaserDebug_BeamDuration` 0.12 → **0.35 s**, fondu passé en **racine carrée**
      (`alpha = sqrt(rem/dur)`), et faisceau doublé d'un **halo** concentrique
      (`LaserDebug_GlowWidthMult` = 5.0, `LaserDebug_GlowAlphaMult` = 0.3, halo dessiné **avant** le
      cœur, même `BeamStart`/`BeamEnd`). Les 3 clés neuves écrites sur le CDO **et** sur le
      `ChildActorTemplate` (`12_PIEGES §5.27`), relevé sur l'instance PIE à l'appui.
- [x] **Test** : tirer en courant est naturel → ✅ **VALIDÉ par Louis le 2026-08-20**, manche en main : « j'ai tout testé, tout me convient »
- [x] **Test** : le faisceau part du canon même à 3000 uu/s, **ne se dédouble pas**, et s'efface en → ✅ **VALIDÉ par Louis le 2026-08-20**, manche en main : « j'ai tout testé, tout me convient »
      fondu doux → **idem**

- [x] **Correctif mouvement × combat (`D53`, tranché par Louis)** — *« comme le slide est orienté avec
      la souris, quand on veut viser en slidant ça nous fait tourner »*. `BPC_Slide` seul : le virage
      de `D26` ne vise plus le regard **instantané** mais un **cap lissé** `SlideHeadingDir`
      (filtre passe-bas **vectoriel**, `VInterpTo` à `Slide_HeadingFollowSpeed` = 2.5 /s).
      Nouvelles fonctions `InitSlideHeading` (entrée de slide, cap = direction de `CMC.Velocity`) et
      `UpdateSlideHeading(dt, AimDir)` (1ᵉʳ nœud exec de `SlideStep`). `Slide_TurnRate`, la norme de la
      vitesse, `D29`, `D31` et le plancher `bForcedSlide` (`D27`) **inchangés**. Clé ajoutée à
      `PDA_MovementData` / `DA_Movement_Default` / `07_TUNING §5`.
- [x] **Test** : on peut viser à la souris en slidant sans être dévié, **et** garder le demi-tour → ✅ **VALIDÉ par Louis le 2026-08-20**, manche en main : « j'ai tout testé, tout me convient »
      serré à 0.25 s quand on le veut → **en attente du playtest de Louis (R8 / R10)**

- [x] **Correctif mouvement × combat n°2 (`D54` / `D55` / `D56`, J8quater)** — *« il faudrait faire en
      sorte de pouvoir se décoller uniquement si on met la touche opposée au mur […] là on se décroche
      aussi si on regarde sur le côté […] au moins qu'on puisse regarder à droite si on est sur un mur,
      pour pouvoir tirer en étant en wall ride »*. Même conflit que `D53`, sur le wall ride.
      **Deux causes indépendantes**, toutes deux corrigées : (1) `ConfirmWall` traçait le long de
      `ActorRightVector × WallSide` — l'acteur tourne avec la caméra (`bUseControllerRotationYaw`),
      donc la trace de maintien sortait du mur vers 67° → sortie `NoWall` ; elle part désormais le long
      de **`-WallNormal`** mémorisée, portée inchangée (`12_PIEGES §6.21`). (2) `CheckDetachInput`
      jugeait l'input sur un `WishDir` construit dans la **base caméra** — tenir `Z` et tourner la tête
      de 30° suffisait à décrocher ; l'input est désormais reconstruit dans le **repère du mur**
      (`12_PIEGES §6.22`). Sorties renommées et séparées : **`InputAway`** (touche latérale opposée,
      seuil `WallRide_DetachDotThreshold` 0.7 → **0.5**) et **`LookAway`** (nouvelle, regard à plus de
      `WallRide_DetachLookAngle` = **90°** de la direction de déplacement, cosinus précalculé au
      `BeginPlay`). `Grounded` (`D45`), `WallJump` (`D48`), l'accroche illimitée (`D47`), le roulis
      (`D49`), le cooldown same-wall et l'anti-héritage de vitesse de dash : **intouchés**.
- [x] **Test** : on peut viser à 90° pendant un wall ride **sans jamais décrocher**, et on décroche → ✅ **VALIDÉ par Louis le 2026-08-20**, manche en main : « j'ai tout testé, tout me convient »
      **uniquement** avec la touche opposée au mur → **en attente du playtest de Louis (R8 / R10)**

- [x] **Correctif mouvement n°3 (`D57`, J8quinquies)** — *« j'aimerais avoir le timer du dash oui, mais
      aussi faire que sur un long saut on ne puisse pas spam les dash. Donc avoir qu'un seul dash, et
      pour le récup il faut attendre le timer ET avoir touché une surface, donc sol ou wall ride. Car
      là on peut limite voler en spammant les dash. »* `BPC_Dash` seul, en **amendement** : nouveau
      drapeau `bSurfaceTouchedSinceDash`, mis à `false` par `StartDash`, remis à `true` par
      `UpdateSurfaceTouch` (`CMC.IsMovingOnGround()` hors dash, en tête de `TickDash`) et par
      l'abonnement au dispatcher **`OnWallRideStarted`** de `BPC_WallRide`. `CanDash` gagne une
      condition, **rien d'autre n'est touché** : `Dash_Charges`, `Dash_Cooldown`, `UpdateCharges`,
      `D30`, `D37`, `D38`, le gel du slide (`D39`/`D42`), le FOV kick, l'ordre de tick et
      `CanEnterState` sont intacts. Clé `Dash_RequiresSurfaceTouch` (défaut `true`) dans
      `PDA_MovementData` / `DA_Movement_Default` / `07_TUNING §8` — la mettre à `false` restaure
      l'ancien comportement à l'identique.
- [x] **Test** : **un seul dash par saut**, récupéré au contact du sol **ou** d'un wall ride, et aucune → ✅ **VALIDÉ par Louis le 2026-08-20**, manche en main : « j'ai tout testé, tout me convient »
      régression du J5 (slide → dash → slide, pas de blocage à 5625 uu/s) →
      **en attente du playtest de Louis (R8 / R10)**

- [x] **Aide à la visée — passe 2 (`SPEC_COMBAT §11`), J8sept** — *« ce n'est pas un line trace mais plus
      un sphere trace, pour avoir une hitbox beaucoup plus permissive… c'est trop dur surtout avec la
      speed accumulée »*. `ResolveShot` réécrite (14 → **30** nœuds) : passe 1 line trace, puis
      **si et seulement si** la passe 1 ne touche rien, `SphereTraceByChannel` de rayon
      `WeaponData.TraceRadius` (25 uu), **filtrée `BPI_Damageable`**. Nouvelle sortie **`bAssisted`**,
      et `TryFire` calcule `bHeadshot = IsHeadshot(Hit) AND NOT bAssisted` : **un tir assisté est un
      body shot quoi qu'il arrive.**
      ⚠️ **Contradiction mesurée et signalée, non résolue** : en niveau fermé la passe 1 touche
      toujours un mur, donc l'assistance ne se déclenche quasiment jamais. Encadré dédié dans
      `SPEC_COMBAT §11` + `12_PIEGES §6.24` — **arbitrage de Louis attendu**.
- [x] **`IsHeadshot` réel (avancé du J10 au J8sept)** — *« dans la tête ça one shot »*. La fonction ne
      renvoie plus `false` en dur : **`Hit.Component.ComponentHasTag("Head")`** (4 nœuds, aucun cast).
      **Écart assumé** vs `SPEC_COMBAT §5.1` (qui prescrivait `Hit.Component == Hit.Actor.HeadHitbox`,
      donc un cast vers un `BP_EnemyBase` qui n'existe pas) : justifié et écrit dans la spec.
- [x] **`BP_TargetDummy.HeadHitbox`** — `SphereCollision` enfant de `TargetMesh`, tag `Head`, rayon
      **50 uu monde**, centre **+75 uu** au-dessus du pivot. Blocage du canal `Weapon` posé **dans le
      graphe** au `BeginPlay` (`12_PIEGES §5.15`/`§5.26`). Les 7 cibles du sandbox **re-posées**
      (`12_PIEGES §5.35`). Valeurs dans `07_TUNING §16`.
- [x] **Test headless (PIE, recette `12_PIEGES §4.11`)** — 4 mesures : 2 tirs au corps `100 → 50 →
      détruite` · 1 tir dans la tête `→ détruite` (impact relevé **sur la sphère**, pas sur le cube) ·
      tir assisté hors du cube `→ −50`, **pas −150** · tir au mur `→ 0 dégât`, et un tir rasant une
      arête de mur ressort à **15 000 uu** (le filtre `BPI_Damageable` jette le mur).
- [x] **Test manche en main (R8/R10)** : le headshot se sent, l'assistance ne vole rien → → ✅ **VALIDÉ par Louis le 2026-08-20** : « tout est good pour moi, le game feel commence vraiment à être sympa »
- [x] **DETTE J8 SOLDÉE — `Laser_TraceRadius = 25` pilote enfin l'aide à la visée** *(2026-08-20, J8oct)*.
      Symptôme d'origine : la passe 2 de `SPEC_COMBAT §11` ne se déclenchait que si la passe 1 « ne
      touchait rien », or le canal `Weapon` bloque le décor → en niveau fermé la passe 1 touchait
      presque toujours le mur derrière la cible (**mesuré** : tir à 11 uu du corps → passe 1 sur le mur
      442 uu derrière → 0 dégât). C'était la famille D40 / `AddSpeedGain` : une clé de tuning sans effet.
      → **Ce qui a changé dans `BP_LaserWeapon.ResolveShot` (30 → 36 nœuds)** : (1) le gate porte sur
      « la passe 1 a-t-elle touché une **cible** `BPI_Damageable` » et non plus « a-t-elle touché
      quelque chose » ; (2) la passe 2 est un **`SphereTraceMultiByChannel`** parcouru par un
      `ForEachLoopWithBreak` qui retient le **premier** hit `BPI_Damageable` ; (3) **garde d'occlusion**
      `(NOT Hit1.bBlockingHit) OR (h.Distance < Hit1.Distance)`, sinon `break` — on ne tire jamais à
      travers un mur ; (4) **la sortie finale renvoie `Hit1` avec son vrai `bBlockingHit`**, ce qui fait
      ressortir l'impact décor et empêche le faisceau de filer à 15 000 uu.
      → **Prouvé en PIE, 7 mesures** : corps précis `−50` · tête précise `one-shot` · **tir à 11 uu du
      corps avec mur derrière `−50`** (était `0`) · assisté sur `HeadHitbox` `−50` et pas `−150` ·
      mur avec cible 1182 uu derrière `0 dégât`, faisceau **sur le mur** à 3642 uu · mur simple 1000 uu ·
      miss total 15 000 uu. `07_TUNING §11` repassé en `À CALIBRER`, `SPEC_COMBAT §11` réécrit.
      ⚠️ **Correctif final : ce n'est PAS la forme retenue.** Voir la ligne suivante.
- [x] **CORRECTIF FINAL DE LA DETTE J8 — un SEUL sphere trace** *(2026-08-20, J8nonies)*.
      Louis a reformulé sa demande : *« au lieu d'un line trace ce soit un sphere trace pour être
      légèrement plus permissif. Je ne veux pas de réduction de dégâts et de traces qui sont effectués.
      C'est juste pour avoir un peu de mercy avec le joueur. »* Le modèle à 2 passes du J8oct était une
      **sur-interprétation** : il compliquait sans servir l'intention, et sa règle « l'assistance ne
      donne jamais de headshot » contredisait « je ne veux pas de réduction de dégât ».
      → **`ResolveShot` : 36 → 15 nœuds.** Le `LineTraceByChannel`, le `MultiSphereTraceByChannel`, la
      boucle `ForEachLoopWithBreak`, la garde d'occlusion, les 4 `Branch` et 3 des 4 `ReturnNode` sont
      **supprimés**. Il reste **un** `Collision|SphereTraceByChannel` (caméra → `ControlRotation` brute
      × `Range`, rayon `WeaponData.TraceRadius`, canal `TraceTypeQuery3`, `bTraceComplex = false`,
      `ActorsToIgnore = [OwnerCharacter]`, `bIgnoreSelf = true`) et un `ReturnNode`.
      → **Sortie `bAssisted` supprimée** de la signature ; dans l'`EventGraph` (32 → 30 nœuds) le `NOT`
      et le `AND` disparaissent, `IsHeadshot` alimente `ProcessHit.bHeadshot` **en direct** :
      **un headshot obtenu par le rayon vaut 150 pv pleins.**
      → **`Laser_TraceRadius : 25 → 12`** (`07_TUNING §11`) — 25 avait été dimensionné pour l'ancien
      design et n'a jamais été joué ; sur un corps de 60 uu il se verrait. **12 est le curseur** :
      20 si trop sec, 6 si ça touche des choses ratées.
      → **Prouvé en PIE, 5 mesures** (`TraceRadius = 12`) : corps précis `100 → 50` · tête précise
      **détruite en 1 coup**, impact à exactement 50.0 uu du centre de la `HeadHitbox` · **8 uu à côté
      du corps `−50`**, impact sur l'arête `(1030, −4970)` · **30 uu à côté `0 dégât`**, faisceau
      au-delà sur le mur à 2602 uu · mur en face **`0` et faisceau arrêté à 1000.0 uu**.
      → Audits : 1 racine exec / **0 nœud mort** dans les deux graphes, **un seul `type_id` de trace**
      dans `ResolveShot`, tous les `self` directs (2.21), compilation `warnings_as_errors = True` verte.
      `SPEC_COMBAT §11` réécrit (le modèle 2 passes devient une note historique), §2/§3.1/§3.3/§12 alignés.
      → ✅ **VALIDÉ par Louis le 2026-08-20** — commit `c4b6473`.

> Reporté hors J8, volontairement : `ApplyRecoil` (`§3.6`, exige un
> `BP_PlayerCameraManager` custom → J14), chaleur du tir (J9 — ~~gate heat~~ : il n'y a **plus de
> gate**, cf. `11_ARBITRAGES D58`), gate health (J12),
> `bUseMuzzleConfirmTrace` (`§3.4`, défaut `false`), decals / VFX d'impact décor (J14).

### J9 — Heat : jauge de discipline de tir

> **Refondu avant d'être commencé — `11_ARBITRAGES D58` (2026-08-20).**
> **Le verrou de tir de 1,5 s est supprimé.** La chaleur ne bloque plus rien : elle monte sur les
> **tirs ratés**, se rachète par les **headshots** et par la **vitesse**, et coûte du **style**.
> Motif : `SPEC_COMBAT §1` — *« le combat est un sous-produit du mouvement, jamais son
> interruption »*, et ce verrou était la **seule interruption du jeu**.

*(implémenté le 2026-08-20, cf. `Docs/Journal/2026-08-20_J9_Heat.md`)*

- [x] **`PDA_WeaponData` : 4 propriétés ajoutées** (`08_DATA_SCHEMAS §3`) — `HeatPerMissedShot`,
      `HeatCoolPerHeadshot`, `HeatCoolRateAtSpeed`, `HeatCoolSpeedThreshold`, `DA_Weapon_Laser`
      renseigné (`11 / 25 / 20 / 3000`) et **relu**. ⛔ **Rien supprimé** : les 6 clés `INACTIVE`
      (`HeatPerShot`, `HeatDecayRate`, `HeatDecayDelay`, `OverheatDuration`,
      `OverheatExitThreshold`, `OverheatDecayMultiplier`) sont en place, **inertes, lues par
      personne** (`07_TUNING §11`). 25 → **29** propriétés, comptées.
      → catégorie réelle **`Heat`** et non `Combat` : c'est celle des 3 clés de chaleur du J8.
- [x] **`BPC_Heat`** (`Weapons/Laser/`, composant `Heat` sur `BP_LaserWeapon`) : 21 variables,
      18 fonctions, **`EventGraph` vide**, timer `Heat_TickInterval` par `SetTimerByFunctionName`.
      **Ni décroissance passive, ni délai, ni verrou, ni condition de sortie** (`SPEC_COMBAT §4`).
      → ⚠️ **`CurrentState : E_HeatState` remplacé par `bWarningActive` / `bOverheatActive`** — aucun
      outil ne crée une variable typée enum (`12_PIEGES §5.2`). Même information, `E_HeatState`
      intact et toujours valide. Idem pour le dispatcher :
      **`OnHeatChanged(Ratio, HeatValue, bWarning, bOverheat)`**. Écart écrit dans `SPEC_COMBAT §4.4`.
      → `Style_Loss_Heat` n'a **aucun DataAsset hôte** (le style n'en a pas avant le J18) : portée par
      `BPC_Heat.StyleLossHeatPerSecond`, `Instance Editable`, défaut **0.20** (`07_TUNING §14`).
- [x] **Sources et puits** : `+Heat_PerMissedShot` **uniquement** si le tir n'a touché aucun acteur
      `BPI_Damageable` · `−Heat_CoolPerHeadshot` sur headshot · `−Heat_CoolRateAtSpeed` /s tant que
      la vitesse horizontale ≥ `Heat_CoolSpeedThreshold`. **Un body shot ne fait rien bouger.**
      → **Les 4 prouvés en PIE**, mesures dans le journal.
- [x] **`TryFire`** : **il n'y avait aucune gate d'overheat à supprimer** — le J8 n'avait pas
      implémenté la chaleur. Nouvelle fonction `BP_LaserWeapon.ApplyShotHeat(Hit, bBlockingHit)`
      (9 nœuds), insérée dans l'`EventGraph` par `create_node` + `connect_pins` (30 → 34 nœuds,
      les 30 `type_id` d'origine rediffés).
      → ⚠️ **Correctif d'ordre trouvé en PIE** : posée **après** `ProcessHit` comme le prescrivait la
      spec, elle classait un **headshot létal en tir raté** (+11 au lieu de −25) — `ProcessHit`
      détruit la cible, donc le `Cast<BPI_Damageable>` d'après échoue. Déplacée **juste après
      `ResolveShot`**, avant tout dégât. `SPEC_COMBAT §3.1` réécrit, `12_PIEGES §6.25`.
- [-] **`MPC_Global.HeatRatio`** (+ `OverheatActive`) — **NON FAIT, reporté au J14, volontairement.**
      `MPC_Global` n'existe pas et **aucun matériau d'arme ne l'échantillonne** : écrire dedans au J9
      aurait produit une valeur que personne ne lit, c'est-à-dire `12_PIEGES §6.24` reconstruit à
      l'identique. Le **J14 crée déjà `MPC_Global`** et fait les matériaux — la couleur de l'arme s'y
      branche en une passe. Ligne ajoutée au J14.
- [x] **`WBP_HeatBar` + affichage provisoire du coût** (`SPEC_UI_HUD §3.3a`/`§3.3b`) : 12 widgets,
      8 blocs sans panneau, ancré `0,1` / `X+48 Y−76` / `320×14` conformément au `§2` ligne G.
      Ligne chiffrée `HEAT 11.0 | STYLE -0.20/s`, **cachée** sous `Heat_WarningThreshold`, **visible**
      au-dessus. ⛔ Aucun pourcentage inventé — `CurrentHeat` et `GetCurrentStylePenalty()` sont lus.
      ⛔ Ni icône de verrou, ni crosshair barré, ni clic refusé.
      → **Reporté au J19** (habillage, R4) : ~~remplissage **continu** du dernier bloc~~,
      pulse en `Warning`, clignotement 6 Hz à `Heat_Max`.
      → ✅ **Le remplissage continu a été AVANCÉ au J11** (`D66`, 2026-08-21) sur demande de Louis :
      `alpha = Clamp(DisplayRatio × 8 − Index, 0, 1)` + `FInterpTo(HeatBarFillSpeed)` dans le Tick
      du widget. `SetHeat` n'a pas été modifiée.
      → ✅ **`S_Heat_Warning` a été câblé au J11-audio** (event lié `BPC_Heat.OnWarningEntered` dans
      `BP_LaserWeapon`) : le dispatcher **a** un abonné depuis le 2026-08-21.
      Restent au J19 : le pulse et le clignotement.
      → **Provisoire et daté** : c'est `BPC_Heat` qui crée la jauge et la pousse (`PC_Overdrive` n'a
      aucun accès au composant). Au J19 `WBP_HUD` s'abonne à `OnHeatChanged` — 3 nœuds à retirer.
- [ ] **⏳ DETTE DATÉE AU J18 — câblage réel de `Style_Loss_Heat`.** `BPC_StyleMeter` n'existe qu'au
      **J18** : au J9, `BPC_Heat.GetCurrentStylePenalty()` **calcule et fait afficher** la perte,
      mais **personne ne la consomme**. Au J18, brancher le timer de chaleur sur
      `BPC_StyleMeter` (`SPEC_SCORE_RANK §4.2b`) — la valeur affichée devient la valeur appliquée,
      **rien n'est à réécrire**.
      → **Pourquoi l'affichage provisoire existe** : sans lui, le J9 livrerait une jauge qui bouge
      et **ne coûte rien**, donc **impossible à juger et à calibrer**. C'est exactement le piège
      `Laser_TraceRadius` du J8 (`12_PIEGES §6.24`) — une valeur de tuning qui ne pilote rien, qu'on
      croit régler et qui ne change rien : **deux chantiers perdus**. La mécanique doit rester
      **jugeable dès le J9**.
- [x] **Test (R8)** : la jauge dit **« tu arroses »**, jamais **« attends »**. Je n'ai à aucun
      moment eu à cesser de tirer pour laisser refroidir. Viser la tête devient tentant **pour
      refroidir**, pas seulement pour les dégâts. Checklist complète : `SPEC_COMBAT §12`.
      → ✅ **VALIDÉ par Louis le 2026-08-20**, en **deux** playtests.
      **1ᵉʳ** : les 4 règles de `D58` passent (headshot qui refroidit, vitesse qui refroidit, rien
      qui bouge à l'arrêt, non-régression J8) mais **les 8 blocs ne se dessinaient pas** — deux
      causes empilées, corrigées et **revérifiées à l'image** (`12_PIEGES §5.43`).
      **2ᵉ** : « les barres sont bien affichées », « **le refroidissement se mérite, c'est bien sans
      trop punir** », « je valide ».
      → ⏳ **Une question reste ouverte, et elle ne peut pas se trancher aujourd'hui** : *« sans trop
      punir, ça je ne peux pas trop le savoir, on verra quand on implémentera la jauge de style »*
      (Louis). **Le vrai jugement de `Style_Loss_Heat` appartient au J18**, quand la perte affichée
      devient la perte appliquée. Reporté dans la dette J18 ci-dessous.

> ✅ **Bug hors J9 — RÉSOLU le 2026-08-20** (`12_PIEGES §6.26`, `Docs/Journal/2026-08-20_J9bis_Instigator_ChildActor.md`).
> Cause racine : `ChildActor_Laser.bSetOwner` valait `false` — **le défaut moteur d'UE 5.8**. Sans lui
> `UChildActorComponent::CreateChildActor` n'assigne jamais `Params.Owner`, donc `GetOwner()` renvoyait
> nul et le `Cast To Character` du `BeginPlay` partait en `CastFailed` (pin non connecté, arrêt muet).
> Correctif : **une case à cocher**, zéro nœud modifié. Prouvé en PIE par A/B sur un tir réel —
> `S_DamageInfo.Instigator` passe de `None` à `BP_PlayerCharacter_C_0`.

### J10 — Headshots & feedback
- [x] Hitboxes de tête, détection, multiplicateur — **fait en avance au J8sept** (`ComponentHasTag("Head")`,
      `BP_TargetDummy.HeadHitbox`, `50 × 3.0 = 150 > 100 pv` prouvé en PIE). Reste à porter sur
      `BP_EnemyBase` au J12 : composant `HeadHitbox` **+ tag `Head`**, les deux obligatoires.
- [x] **Portage sur un vrai ennemi — fait le 2026-08-20** (`Docs/Journal/2026-08-20_J10_Grunt_Cablage.md`).
      `HeadHitbox` + tag `Head` sur `BP_EnemyBase`, et **la frontière tête/corps enfin tranchée**
      (`12_PIEGES §6.23` soldé). La règle : une sphère centrée sur l'axe de la capsule n'est
      touchable que là où elle **déborde** — `zone = h ± sqrt(R² − r²)` — donc tant que la capsule
      couvrait la tête, **aucune hitbox de tête crédible n'était possible** (il fallait `R > r = 70`,
      soit une tête plus large que le corps). Correctif : **la capsule s'arrête au cou** (`Z 0→300`)
      et la sphère vit au-dessus. Mesuré en PIE : zone **`Z 296.6 → 375.6`**, 79 × 90 uu, plus
      étroite que les épaules. Valeurs dans `07_TUNING §13`.
- [x] **Socle ennemi, avancé du J12** : `BPC_Health` (4 fonctions, 2 dispatchers), `PDA_EnemyData`
      (18 propriétés), `BP_EnemyBase` (`ApplyEnemyVisuals` appelée depuis le Construction Script
      **et** le `BeginPlay` → l'ennemi est visible et dimensionné **dans l'éditeur**, donc utilisable
      pour le mapping), `BP_Enemy_Grunt`, `DA_Enemy_Grunt`, 3 instances dans le sandbox.
- [x] **Grunt importé et matérialisé** : `SK_Enemy_Grunt`, `SKEL_Enemy_Humanoid`, **6 AnimSequence**
      (import manuel par Louis — `12_PIEGES §5.52`), 3 `MI_Enemy_*` aux tokens de `PALETTE.md`.
- [x] **50 SFX importés** (`SoundWave`) dans `Audio/SFX/{Combat, Enemy, Movement}`.
- [x] **Son d'ennemi câblé** : `HitSFX` / `DeathSFX` lus depuis `EnemyData` dans `ApplyDamage`.
- [x] `BPI_Damageable` + `S_DamageInfo` — faits au J8
- [x] **Hitmarker, hit-stop et son de headshot — implémentés le 2026-08-21** (J10bis,
      `Docs/Journal/2026-08-21_J10bis_Hitmarker_HitStop.md`). **En attente du playtest de Louis :
      c'est lui qui décide si le Test 4 passe** (R8 / R10).
      → **`BPC_HitStop`** (`Core/`, sur `PC_Overdrive`) — propriétaire **unique** du time dilation.
      `RequestHitStop(RealDuration, Dilation, Priority) → bAccepted`, priorité strictement
      supérieure, cadence `HitStop_MinInterval`, `EndHitStop` rappelée au `BeginPlay` **et** à
      l'`EndPlay` (anti-freeze). **D59** — la durée « en temps réel » de la spec est obtenue par
      un timer monde de durée `RealDuration × Dilation` : Blueprint n'expose aucun timer non
      dilaté, et le monde avançant au rythme `Dilation`, les deux sont exactement équivalents.
      → **`WBP_Hitmarker`** (`UI/HUD/`) — X de 4 traits diagonaux + halo blanc (8 `Image`),
      3 paliers `Body / Headshot / Kill` **sans enum** (deux booléens et la priorité
      `Kill > Headshot > Body` de `SPEC_UI_HUD §3.9`). La taille et la rotation du palier sont un
      `RenderScale` / `RenderTransformAngle` posés sur **le widget entier**, dont le pivot
      `(0.5, 0.5)` est le centre de l'écran — donc un seul réglage par palier au lieu de
      re-calculer 8 slots. Géométrie **mesurée en PIE** : `off = 6.364 px`, halo `14 × 6`,
      cœur `10 × 2`, angles `±45°` — conforme au calcul `(Gap + Length/2) × √2/2`.
      → **Son de headshot** : `DA_Weapon_Laser.headshotSFX` = `S_Laser_Hit_Head_01`, joué en 2D
      **avant** l'appel au hit-stop (`SPEC_COMBAT §5.4` précaution 5). `fireSFX` et `impactSFX`
      remplis au passage — `PlayFireFX` les jouait déjà depuis le J8, **les trois slots étaient
      simplement vides**.
      → Chaîne : `ProcessHit` → `SendHitFeedback` → `PC_Overdrive.NotifyHitConfirmed` →
      hit-stop (si headshot) + hitmarker. **`ProcessHit` n'a reçu qu'un seul nœud** (16 → 17) :
      le graphe validé au J8 n'a pas été réécrit.
- [x] **SFX de mouvement et d'arme câblés — le 2026-08-21** (J11,
      `Docs/Journal/2026-08-21_J11_Anim_SFX.md`). **30 des 50 WAV sont joués** (17 mouvement +
      13 arme), plus les 9 sons d'ennemi du J10. **En attente du playtest de Louis.**
      → **La crainte « ils touchent 5 Blueprints validés » était infondée.** `SPEC_AUDIO §8.2`
      impose de déclencher sur les **dispatchers**, jamais sur l'input — donc tout se câble depuis
      l'extérieur. **`BPC_MovementState`, `BPC_Slide`, `BPC_Dash` et `BPC_WallRide` n'ont reçu
      aucune modification.** Seuls `BP_PlayerCharacter` (+18 nœuds de routage) et `BP_LaserWeapon`
      (+9) ont bougé.
      → Nouveau composant **`BPC_PlayerAudio`** : 9 tableaux `SoundBase[]`, tirage aléatoire,
      pitch ±5 %. **Pas de `SC_*`** — aucun toolset MCP ne crée un `SoundCue` ; les tableaux rendent
      la même chose et se remplaceront par un Cue sans toucher aux graphes (`SPEC_AUDIO §8.2a`).
      → `PlayLanding` consomme **`bWasHardImpact`**, que `OnLandedSpeed` diffusait déjà : pas de
      second seuil concurrent (R3).
      → **Restent** les 4 boucles (slide, wall ride, vent ×2 — exigent un `AudioComponent`
      persistant, `§8.3 r4`) et `S_Dash_Ready` (pas de dispatcher de recharge sur `BPC_Dash`) → J14.
- [x] **`ABP_Enemy` — le Grunt est en idle depuis le 2026-08-21** (J11). `SequencePlayer` sur
      `A_Enemy_Idle` en boucle → `OutputPose`, assigné par `SetAnimInstanceClass` **en queue de
      `ApplyEnemyVisuals`** — donc dans le graphe (`12_PIEGES §5.56`) et visible **dans l'éditeur**.
      → **L'asset vide a été créé à la main par Louis** : aucun toolset ne crée un `AnimBlueprint`
      (choisir un squelette ouvre une modale, qui fige l'éditeur — cf. le J1). Même famille que les
      enums et les `AnimSequence`.
      → Les 5 autres animations restent inutilisées jusqu'à la FSM du **J13**.
- [x] **Test** : un headshot procure une vraie satisfaction (Test 4)
      → ✅ **VALIDÉ par Louis le 2026-08-21**, manche en main : *« c'est good j'ai testé ça me
      convient »*. Le headshot fonctionnait déjà (2026-08-20 : tir à la tête létal, deux tirs au
      corps) ; le Test 4 portait sur la **satisfaction**, et les trois retours qui la portent —
      hitmarker (visuel), hit-stop (temporel), `S_Laser_Hit_Head_01` (sonore) — sont livrés au
      J10bis et au J11. **Reporté dans `10_DEFINITION_OF_DONE §3`.**
      → ⚠️ Ce qui n'a **jamais** pu être vérifié sans lui reste vrai et vaut pour la suite : le tir
      headless (`SlateInspector.PressKey`) est sans effet dans cet éditeur — `Windows("list")` rend
      `[]`. **Aucun pixel de hitmarker n'a été regardé par un outil** ; c'est l'œil de Louis qui a
      fait foi (`12_PIEGES §5.43`).
      → ⚠️ **Ce qui N'A PAS pu être vérifié sans lui** : le tir headless (`PressKey` de
      `SlateInspector`) est resté sans effet dans cette session d'éditeur — `Windows("list")` rend
      `[]` et `CaptureEditorImage` répond *« Failed to capture any editor windows »*. Le tir n'est
      donc **jamais parti** (`BeamEnd` relu à `(0,0,0)`, PV de l'ennemi inchangés), et **aucun
      pixel du hitmarker n'a été regardé** — ce que `12_PIEGES §5.43` exige explicitement pour
      une feature d'UI. Ce qui **est** prouvé en PIE : le widget est instancié, sa géométrie est
      calculée juste, le composant est en place et ses valeurs sont bonnes.

> **Journée coûteuse en débogage, et la leçon est écrite.** Le one-shot systématique a demandé
> **six diagnostics avant le bon**, dont deux faussés par mes propres sondes. Trois pièges neufs en
> sont sortis — `12_PIEGES §5.62` (littéral perdu sur un nœud opérateur), **`§5.63`** (nœud pur
> ré-évalué après mutation de ce dont il dépend), **`§5.64`** (rayon de collision non mis à
> l'échelle) — et une règle : **`CLAUDE.md` R12 — devant un bug, on instrumente, on fait tester
> Louis, on lit le chiffre. Et on valide l'instrument avant de lui faire confiance.**

### J11 — Melee & wall slam  *(implémenté le 2026-08-21, cf. `Docs/Journal/2026-08-21_J11_Melee_WallSlam.md`)*
- [x] `BPC_Melee` : sphere trace, cooldown — **montage reporté**
      → composant **autonome** sur `BP_PlayerCharacter` (`Weapons/Melee/`) : 15 variables,
      6 fonctions, `EventGraph` de 2 nœuds. Aucun des 4 `BPC_*` de mouvement n'a été touché.
      → `MultiSphereTraceByChannel` depuis la **caméra** sur `ControlRotation` brute, canal `Weapon`
      (`TraceTypeQuery3`), rayon `Melee_Radius`, portée `Melee_Range`. Dédoublonnage **par acteur**
      via `HitActorsThisSwing` (`SPEC_COMBAT §13.5`) : une cible touchée à la fois sur sa capsule
      et sur sa `HeadHitbox` ne prend les dégâts **qu'une fois**.
      → **Le montage `AM_Melee_Punch` n'existe pas et n'était pas nécessaire** : `SPEC_COMBAT §6`
      prévoit le **filet de sécurité** (un `Set Timer by Event(Melee_WindupTime)` en parallèle de
      l'`AN_MeleeHit`). Ici il n'y a que le timer, et `bSwingResolved` empêche déjà le double coup
      le jour où l'anim arrivera. **Le gameplay ne dépend d'aucun asset d'anim** — J14.
- [x] Knockback + `BPC_KnockbackReceiver`
      → composant **autonome** sur `BP_EnemyBase` (`Enemies/Base/`) : 17 variables, 5 fonctions,
      `EventGraph` de 10 nœuds (`BeginPlay` + `Tick`).
      → `LaunchCharacter(XY+Z override)`, **jamais `Simulate Physics`** (`SPEC_COMBAT §7.1`).
      Pas d'appel à `SetMovementMode(Falling)` : `CMC::HandlePendingLaunch` le fait déjà.
      → **`LastFrameVelocity` échantillonnée par un Tick actif UNIQUEMENT pendant le vol**
      (`SPEC_COMBAT §13.6`) — `SetComponentTickEnabled(false)` au `BeginPlay` et à la fermeture
      de fenêtre. Le composant ne coûte rien tant que personne ne frappe.
      → **Il lit lui-même `EnemyData`** (`KnockbackResistance`, `bCanBeWallSlammed`) en castant son
      owner : **zéro nœud ajouté au `BeginPlay` validé de `BP_EnemyBase`**.
      → **`bNotifyRigidBodyCollision` et `bUseCCD` posés dans le graphe** au `BeginPlay`, pas en
      propriété (`12_PIEGES §5.15`/`§5.56`) — parades `SPEC_COMBAT §13.7` et `§13.8`.
- [x] Détection d'impact mural + dégâts
      → `Event Hit` de `BP_EnemyBase` → `OnOwnerHit`. Garde `bIsAirborneFromKnockback && !bSlamConsumed`,
      mur reconnu par `abs(ImpactNormal.Z) < WallSlam_MaxNormalZ`, seuil `WallSlam_MinImpactSpeed`,
      dégâts `Clamp(ImpactSpeed × WallSlam_DamagePerSpeed, 0, WallSlam_Damage)`,
      **`Instigator` = le joueur**, jamais le mur (crédit de score, `E_StyleEvent.WallSlamKill`).
      → Anti-blocage : `Knockback_MaxFlightTime` armé systématiquement, fenêtre aussi fermée par
      `Event Landed` et par le slam (`SPEC_COMBAT §13.12`).
- [x] **`D60` — deux clés disaient la même chose, elles ont été séparées.** `SPEC_COMBAT §7.2`
      gardait le décollage avec `WallSlam_MinImpactSpeed` (1500) alors que `07_TUNING §13` définit
      `Knockback_MinImpulse` (800) comme exactement ce seuil. **Décollage → `Knockback_MinImpulse`,
      dégâts muraux → `WallSlam_MinImpactSpeed`.** Spec réécrite.
- [x] **Hit-stop et hitmarker** : `PC_Overdrive.NotifyMeleeHit(Duration, bKilled)` (8 nœuds) —
      `RequestHitStop(Melee_HitStop, HitStop_TimeDilation, HitStopMeleePriority = 20)` + hitmarker.
      **Un seul hit-stop par swing** (`bHitStopThisSwing`), quel que soit le nombre de cibles.
      `BPC_HitStop` reste le **propriétaire unique** du time dilation (`SPEC_COMBAT §5.4`).
- [x] **Refonte après le 1ᵉʳ playtest** — *« il va beaucoup trop loin c'est abusé »*, *« je veux un
      vrai impact… il prend très vite de la vitesse mais l'ennemi est grand et lourd donc il freine
      très vite »*, *« sinon tout fonctionne, on peut kill quand il touche un mur »*.
      → **`D61` — la cause était dans le moteur, pas dans une valeur.** `CMC.FallingLateralFriction`
      vaut **0** par défaut : en `MOVE_Falling` sans input, **rien** ne freine l'horizontale.
      L'ennemi partait à 3500 uu/s et gardait *exactement* 3500 jusqu'au sol — « poids plume » est
      la description littérale du profil. Nouvelle clé **`Knockback_AirDrag` = 2.5 /s** poussée dans
      `FallingLateralFriction` au décollage et **restaurée** à sa valeur d'origine en fin de fenêtre
      → décroissance **exponentielle**, perte maximale juste après l'impact.
      `Melee_Knockback` **3500 → 2800**, et `WallSlam_MinImpactSpeed` **1500 → 900** (avec la
      traînée, un seuil à 1500 réduisait la fenêtre de slam à ~330 uu et aurait cassé la seule chose
      que Louis a validée). Vol ~875 uu au lieu de ~2100.
      → **`D62` — le piège de la journée, et il est structurel.** Les nouvelles valeurs étaient
      écrites **et relues correctes** sur le CDO *et* sur le template SCS, et les 6 Grunts en PIE
      lisaient toujours `AirDrag = 0` / `MinImpactSpeed = 1500`. **Un acteur déjà posé fige sa propre
      copie des défauts d'un composant**, et PIE clone le monde éditeur, pas le CDO. Sauver et
      recharger la map n'y change rien (`12_PIEGES §5.75`). Correctif = ce que
      `10_DEFINITION_OF_DONE §5` exigeait déjà : **6 propriétés déplacées vers `PDA_EnemyData`**,
      lues au `BeginPlay` par `CacheRefs` (20 → 32 nœuds), variables du composant passées en
      **caches non `Instance Editable`**. Effet de bord bienvenu : **la traînée devient per-ennemi**,
      le Tank freinera plus fort que le Grunt sans une ligne de code.
      → **`ReceiveKnockbackImpulse` s'était empilé à 46 nœuds** (chaque nœud en double) après une
      écriture avortée : l'ennemi aurait été **lancé deux fois par coup**, et ça compilait vert.
      Invisible au contrôle d'orphelins (la chaîne empilée est reliée à elle-même) ; trouvé par
      **comptage des `type_id`**. Purgé et réécrit → 25 nœuds, 0 doublon (`12_PIEGES §2.2c`).
- [x] **Refonte après le 2ᵉ playtest** — *« il ne prend pas assez de recul »* + *« quand je l'envoie
      à la verticale, genre je regarde le ciel, il part méga super haut !! »*.
      → **`D63` — un seul bug expliquait les deux plaintes.** `Impulse = Camera.Forward × Knockback`
      était **la formule de la spec**, et nez au zénith `Camera.Forward = (0,0,1)` : toute l'impulsion
      devenait verticale (3100 uu/s → **apex ~49 m**), puisque `Knockback_AirDrag` ne freine que le
      **latéral**. La même cause raccourcissait le recul : dès qu'on visait un peu haut, une part de
      l'impulsion partait en altitude au lieu d'aller loin.
      → Le pitch **sort** de la direction : `Dir = MakeRotator(0, ControlRotation.Yaw, 0).Forward`.
      `Melee_KnockbackUp` devient la **seule** source de vertical → temps de vol constant (~0.61 s)
      quel que soit le regard. Le clamp de pitch a été écarté : à 4500 uu/s même 25° donnent encore
      ~2000 uu de vertical, et il aurait fallu recalibrer l'angle à chaque changement de la clé.
      **Le yaw seul règle le cas par construction, pas par dosage.**
      → C'est gratuit en gameplay : `SPEC_COMBAT §7.3` exclut déjà sols et plafonds du slam
      (`WallSlam_MaxNormalZ`), **un mur se vise au yaw**. Et le **trace** reste sur la caméra complète,
      pitch compris — on frappe toujours un ennemi en contrebas.
      → **`Melee_Knockback` 2800 → 4500** : l'impulsion étant entièrement horizontale, elle va
      **entièrement** dans la distance. Portée ~1400 uu (contre 875), freinage toujours net
      (4500 → ~980 uu/s à l'atterrissage). La vitesse ne passe sous `WallSlam_MinImpactSpeed` qu'après
      l'atterrissage : **toute la trajectoire est slammable.**
- [x] **Refonte après le 3ᵉ playtest** — *« encore un poil plus de force »* + *« un peu plus de
      verticalité, il rase un peu trop le sol quand on vise haut »*.
      → **`D64` — le pitch revient, mais sur l'axe Z SEULEMENT.** `D63` avait supprimé *toute*
      influence du regard vertical : trop absolu. Ce qu'il fallait tuer n'était pas la verticalité,
      c'est que **le pitch pilotait la direction** — donc une impulsion non bornée sur un axe sans
      traînée. Désormais `Lift = Melee_KnockbackPitchBoost × sin(Clamp(Pitch, 0°, 90°))` **ajouté**
      à `Melee_KnockbackUp`, et `Impulse = MakeVector(Dir.X·K, Dir.Y·K, Up + Lift)`.
      **Les deux axes sont indépendants** : viser haut ajoute du Z sans retirer d'horizontale, le
      vertical est borné par une **clé** et non par un angle à recalibrer, et viser vers le bas
      n'ajoute rien. Apex au zénith : **326 uu** contre 4900 avant `D63`.
      → **`Melee_Knockback` 4500 → 5500**, portée ≈ 1720 uu. La clé a fait `3500 → 2800 → 4500 →
      5500` : ce n'est pas de l'hésitation, `D63` a changé entre-temps **ce que la valeur signifie**.
      → **Piège attrapé au contrôle, pas en jeu** : la forme `Up × (KnockbackUp + Lift)` résolvait
      l'addition en nœud `vector+vector` **à pins flottants**, avec une promotion float→vecteur
      implicite. Le résultat était *peut-être* juste — et « peut-être » n'est pas un diagnostic
      (R12). Réécrit en `MakeVector` explicite. Nouveau piège **`12_PIEGES §5.76`**.
- [x] **Refonte après le 4ᵉ playtest (`D65`)** — croquis de Louis : la trajectoire n'était pas une
      parabole mais *« il part fort à l'horizontale, puis ralentit et monte, ensuite redescend d'un
      coup »*.
      → **Le croquis était un diagnostic.** Constante de temps horizontale `1/AirDrag = 0.40 s`
      contre un vol de 1.63 s : l'horizontale perdait 87 % au premier quart, l'ennemi **finissait de
      monter sur place** puis retombait à la verticale. `D61` n'était pas faux, il était **mal dosé
      par rapport au temps de vol**. Règle posée : **`1/Knockback_AirDrag ≥ t_air`**.
      → `Knockback_AirDrag` 2.5 → **0.6** · `Melee_KnockbackUp` 300 → **600** (à 300 l'apex faisait
      46 uu, l'arc était invisible) · `Melee_Knockback` 5500 → **2700** · `Knockback_MaxFlightTime`
      1.2 → **2.5** (anti-blocage, doit dépasser le vol le plus long) · `WallSlam_MinImpactSpeed`
      900 → **700** (doit rester sous la vitesse de fin de vol la plus basse).
      → ⚠️ **2700 n'est pas « moins de force » que 5500** : la portée dépend de la clé **et** de la
      traînée. À `k = 2.5` il fallait 5500 pour 1720 uu ; à `k = 0.6`, **2700 donnent 2342 uu**.
      → Profil : **48 %** de vitesse horizontale restante à l'atterrissage (contre 13 %) — la
      trajectoire avance jusqu'au bout, donc l'arc est une vraie parabole, et le ralentissement
      reste lisible (−52 %). **Aucun graphe modifié, uniquement du tuning.**
- [x] **Knockback VALIDÉ par Louis le 2026-08-21**, 5ᵉ playtest : *« là le recul et tout est good »*.
      Les passes `D61` → `D65` sont closes.
- [x] **Portée du melee + polish HUD (`D66`)** — *« il faut vraiment être collé, avec la vitesse ça
      casse un peu le rythme »*, + fondus sur les marqueurs et remplissage animé de la jauge de heat.
      → `Melee_Range` 220 → **400**, `Melee_Radius` 60 → **120**. La portée utile n'est pas `Range`
      seule mais **`Range + Radius + rayon de la cible`** : ~350 → **~590 uu**. À 2000 uu/s, 350 uu
      se franchissent en 0.17 s — d'où le « collé ». **Aucun graphe modifié.**
      ⚠️ `DoMeleeTrace` ne teste **aucune occlusion** (choix assumé du J8nonies) : 120 est le plafond
      raisonnable sur un module de grille, au-delà on frapperait à travers une cloison fine.
      → **Aucun toolset MCP ne crée de `WidgetAnimation`** (famille `SoundCue` / `AnimBlueprint`) :
      les deux effets sont pilotés par le **`Tick` du widget**, réglables par une clé, remplaçables
      par une timeline **sans toucher aux appelants**. `ShowHitmarker` et `SetHeat` gardent leur
      signature.
      → `WBP_Hitmarker` : fondu d'entrée `HitmarkerFadeInTime` (0.03 s), fondu de sortie sur le
      reste du palier, `SafeDivide` des deux côtés. Le `HideTimer` n'est plus armé — **une seule
      horloge** pilote l'effet. Couleurs, échelles et angles des 3 paliers **inchangés**.
      → `WBP_HeatBar` : `DisplayRatio` rejoint `CurrentRatio` par `FInterpTo(HeatBarFillSpeed = 9)`,
      et `ApplyBlock` passe du binaire au **continu** (`Lerp(Color_Empty → ActiveColor, alpha)`).
      **`SetHeat` n'a pas été réécrite** — elle contient la ligne de texte, et son `type_id` de
      `SetText` est du genre à mentir (`12_PIEGES §5.72`). Ses 8 `ApplyBlock` deviennent inoffensifs.
      → **Piège** : le 1ᵉʳ `write_graph_dsl` sur l'`EventGraph` du hitmarker l'a **empilé** (45 nœuds,
      tout en double). Pour un `EventGraph` la purge n'est pas « tout sauf le `FunctionEntry` » mais
      **tout, sans exception**. Trouvé par tally de `type_id`, pas par le contrôle d'orphelins.
      → ⚠️ **Aucun pixel regardé** (`12_PIEGES §5.43`) : les deux effets sont prouvés
      structurellement, pas visuellement. Le pipeline de capture ne répond pas dans cet éditeur.
- [x] **Test** : écraser un ennemi contre un mur est la meilleure sensation du jeu
      → ✅ **VALIDÉ par Louis le 2026-08-21**, au **6ᵉ** playtest : *« on est vraiment good là, c'est
      parfait, le tuning ça me convient »*. Le fond était acquis dès le 1ᵉʳ (*« on peut kill quand
      il touche un mur et tout ça marche bien »*) ; les 5 passes suivantes n'ont porté que sur la
      **courbe d'éjection** et la portée du coup — `D61` (le poids) → `D63` (le bug du zénith) →
      `D64` (la verticalité au regard) → `D65` (la parabole) → `D66` (la portée).
      → **Ce que la journée a coûté et pourquoi** : 6 manches. Aucune n'a produit un bug de
      logique — les six retours portaient sur le **modèle** ou le **dosage**, jamais sur du code
      cassé. Même profil que le J6 (wall ride), à l'opposé du J5 (dash, 6 passes de réparation).
      → ⏳ **Le polish HUD de `D66` (fondus + jauge animée) n'a PAS de validation explicite** : il a
      été livré dans la même passe que la portée du melee, et le retour de Louis parle du *tuning*.
      **Aucun pixel n'a été regardé par un outil** (`12_PIEGES §5.43`). À confirmer d'un mot.
      → Ce qui **était** prouvé en PIE, sur les
      il touche un mur ») ; c'est le **poids** qui est en jeu maintenant. Ce qui **est** prouvé en PIE, sur les
      instances : les 8 clés de `BPC_Melee` et les 7 de `BPC_KnockbackReceiver` sont aux valeurs de
      `07_TUNING §12`/`§13` ; `bRefsCached = true` des deux côtés ; `CachedPC` pointe la vraie
      `PC_Overdrive` ; `knockbackResistance = 0` et `bCanbeWallSlammed = true` **relus depuis
      `DA_Enemy_Grunt`** ; capsule du Grunt en `bNotifyRigidBodyCollision = true` **et**
      `bUseCCD = true`. Zéro orphelin sur les 13 graphes, tout compile en `warnings_as_errors`.
      → ⚠️ **Le coup lui-même n'a pas été tiré** : `SlateInspector.PressKey` reste sans effet dans
      cet éditeur (`Windows("list")` → `[]`, déjà constaté au J10bis). Personne n'a mesuré un vol,
      un impact mural ni un dégât de slam.
- [ ] **Reporté au J13, volontairement** : `StopLogic`/`ResumeLogic` (aucun `AIController` n'existe
      encore), `PlayStagger()`, `PlayBounce()`, `A_Enemy_GetUp` (aucune de ces 3 animations n'existe
      — le set du Grunt est `Idle`/`Walk`/`Run` + les 3 clips de charge). Les **branches** de
      `SPEC_COMBAT §7.4` sont en place et ferment proprement la fenêtre ; il ne leur manque que
      l'habillage.
- [ ] **Reporté au J14** : `AM_Melee_Punch` + slot Upper Body, SFX de swing (aucun WAV de melee
      dans les 50 importés), VFX d'impact et son de wall slam.

### J12 — Ennemi de base  *(en cours le 2026-08-21, cf. `Docs/Journal/2026-08-21_J12_Mort_Ragdoll_Dissolve.md`)*
- [x] `BPC_Health`, `BP_EnemyBase`, `PDA_EnemyData` — **faits en avance au J10**, rien à reprendre.
- [x] **Mort : ragdoll puis dissolve** — `D67`, arbitrage de Louis qui **renverse `11_ARBITRAGES D5`**
      (*« dissolve, jamais de ragdoll »*). Le corps part en ragdoll `Death_RagdollDuration` (1.5 s),
      **hérite de sa vélocité**, puis se dissout en `Death_DissolveDuration` (0.5 s) et disparaît.
      → **`M_Toon_Enemy`** créé (`Art/Materials/Master/`) : les 5 paramètres de `M_Weapon_Base` à
      l'identique — pour que les overrides des 3 `MI_Enemy_*` survivent au reparentage, **vérifié
      valeur par valeur avant/après** — plus `DissolveAmount`, `DissolveEdgeColor`,
      `DissolveEdgeIntensity`, `DissolveEdgeSharpness`. Blend `Masked`, clip `0.3333`,
      `bUsedWithSkeletalMesh`. `Mask = Noise + 1 − 2×D` : opaque à `D = 0`, disparu à `D = 1`.
      → **`PHYS_Enemy_Grunt`** : `CreateFromMesh` n'a généré que **2 corps** (pelvis, spine_05) et
      leurs capsules avaient un rayon de **0.5 uu** — inexploitables. Reconstruit à la main en
      **11 corps sphériques** + 10 contraintes. **Une sphère n'a pas d'orientation** : c'est ce qui
      évite de poser des capsules de travers faute de connaître l'axe local de chaque os.
      → `Die` / `StartDissolve` / `UpdateDissolve` sur `BP_EnemyBase` ; `ApplyDamage` ne fait plus
      `DestroyActor` mais appelle `Die`. **`BPC_Health`, `BPC_KnockbackReceiver` et `BPC_Melee` ne
      sont pas touchés.**
      → **`D70`** — un knockback reçu par un **mort** pousse le ragdoll (`AddImpulse` sur `pelvis`)
      au lieu d'appeler `LaunchCharacter`, qui ne fait plus rien sur un CMC désactivé. Sinon un
      melee qui achève un Grunt déjà blessé le ferait tomber sur place.
      → **Deux bugs trouvés en relisant les PINS, pas le DSL** : `SetActorTickEnabled` avait perdu
      son `true` (le dissolve ne serait **jamais** parti, `12_PIEGES §2.28`), et `GetVelocity`, nœud
      **pur**, était réévalué *après* `StopMovementImmediately` donc à zéro — le ragdoll n'aurait
      pas hérité du vol (`§5.63`). Le lecteur DSL affichait les deux comme corrects.
      → **3 nœuds morts purgés**, dont un `SetAnimInstanceClass` en double qui traînait **depuis le
      J11** : trouvé par un détecteur d'accessibilité corrigé (`12_PIEGES §2.2d`, neuf).
- [x] **Notification de score** — `Die()` → `NotifyKillScore()` → `GS_Overdrive.AddKillScore(Points)`
      (`TotalScore`, `KillCount`). **Écart assumé vs `05_ARCHITECTURE §4`** : appel direct plutôt
      que `BPI_ScoreEvent`, parce qu'aucun outil ne crée une Blueprint Interface (`12_PIEGES §5.16`)
      et que la respecter aurait reporté la fonctionnalité à un geste manuel. Le cast est **isolé
      dans une fonction de 6 nœuds** : la bascule vers l'interface ne touchera qu'elle.
      → Les bonus headshot / wall slam de `07_TUNING §14` attendent le **J18** : ils demandent une
      comparaison d'enum que le DSL ne sait pas écrire, et le calcul de score est de toute façon
      l'affaire de `BPC_ScoreManager`.
- [x] **Système d'activation par distance** — `BP_LevelManager` (`Systems/Level/`), **posé dans le
      sandbox**. `BeginPlay` : cache du pawn joueur + **un seul** `GetAllActorsOfClass` + timer à
      `EnemyScan_Rate`. `ScanEnemies` : `DistSquared` sans racine, hystérésis, rejet arrière par
      `Dot(PlayerVelocity, Enemy − Player) < 0`, budget `Enemy_MaxEngagedSimultaneous`.
      → `BP_EnemyBase.SetEngaged(bool)` coupe le **tick du composant mesh** quand l'ennemi est
      dormant : zéro évaluation d'animation. Effet réel et mesurable dès aujourd'hui.
      → Les 4 clés vivent sur `BP_LevelManager` en `Instance Editable` ; défauts posés **sur le CDO
      avant le placement** et **relus sur l'acteur posé** — `12_PIEGES §5.75` évité par construction.
      → ⏳ **La LOS n'est pas implémentée** : sans ennemi qui attaque elle ne changerait rien
      d'observable (piège `§6.24`). Elle vient au J13.
- [x] **1ᵉʳ playtest — le ragdoll était CASSÉ ; réparé au J12bis, cf. plus bas.** *« le ragdoll déconne
      complètement »*, *« les cadavres traversent les murs »*. L'éditeur de Physics Asset montre
      **11 sphères concentriques** : mes colliders sont tous au même point, pas sur leurs os.
      → **La faute est de méthode, pas d'outil** : j'ai posé 11 volumes à l'aveugle — aucun toolset
      ne donne la transform d'un os — en présentant « la sphère n'a pas d'orientation » comme une
      parade. Ça protégeait d'un mauvais **angle**, pas d'une mauvaise **position**. Construire
      sans instrument, c'est-à-dire l'inverse de **R12**.
      → **Interrupteur posé le jour même** : `Death_RagdollDuration = 0` **coupe la physique**
      (un `Branch` dans `Die()`, pas juste une durée nulle) — le jeu est jouable, les ennemis
      meurent et se dissolvent. Remonter la clé rallume le ragdoll, rien d'autre à toucher.
      → **Mesuré** : le maillage est sain (`bounds Z 0→180`) ; `CreateFromMesh` rend 2 corps sur
      34 os avec `rayon = 0.5050` pour `pelvis` **et** `spine_05` — la même valeur sur deux os
      différents est un **plancher**, pas une mesure. Hypothèse (non confirmée) : la **pose de
      référence** du squelette est inutilisable pour la physique.
      → **La sonde a tué mon hypothèse** (`12_PIEGES §5.78`). Le rig est sain : le mesh s'affiche
      debout dans l'éditeur de Physics Asset, qui dessine la pose de référence. Le vrai coupable est
      **une échelle d'environ 100 sur les os**, héritée de l'objet Armature de Blender devenu l'os
      racine — symptôme que le J10 avait relevé (*« 34 os, pas 33 »*) sans en tirer la conséquence.
      Le mesh s'affiche juste car le skinning compense ; **la physique travaille en espace d'os**.
      → **Le témoin qui tranche** : après `Create Body for All Bones`, les **34 corps** sortent
      **tous** à `radius = length = 0.505`. La même valeur sur `head`, `hand_l` et `pelvis` n'est
      pas une mesure, c'est un **plancher**. Facteur calculé sur la capsule englobante générée :
      `0.787 + 2×0.505 = 1.797` unités d'os pour ~180 uu → **≈ 100**.
- [x] **Ragdoll RÉPARÉ et VALIDÉ le 2026-08-21 (J12bis)** — *« c'est parfait, tout fonctionne
      parfaitement au niveau du ragdoll, j'adore »*. `Death_RagdollDuration` remis à **1.5**.
      → La dette d'échelle est **payée, plus contournée** : mesh ré-exporté à 360 uu natifs,
      `Enemy_MeshScale` à `1`, plus aucune échelle sur les os. Détail : journal J12bis.
      → **La cause écrite au J12 était fausse** (« échelle héritée de l'objet Armature ») :
      l'Armature était à `scale = 1`. C'était un **réglage d'export FBX** (`12_PIEGES §5.80/§5.84`).
- [x] **Physics Asset reconstruit et validé à l'œil par Louis** : *« ouais c'est parfait ! »*
      → **21 corps, 20 contraintes**, `bUseCCD` sur tous. 13 os techniques retirés (`root`, la
      racine Armature, les 7 `ik_*`, `clavicle_l/r`, `ball_l/r`), bras rebranchés sur `spine_05`.
      Dimensions saisies **en unités d'os** : bassin `0.14` = 14 uu, cuisse `0.085` = 8.5 uu.
      → **Les centres et rotations viennent de `Auto Orient to Bone`**, pas de moi : c'est
      exactement ce que je ne savais pas calculer, et la seule chose que l'UI apportait.
      La bonne répartition était là depuis le début — l'UI pour les transforms d'os, l'outil pour
      le tri par nom, la mise à l'échelle et le contrôle chiffré.
      → ⚠️ **Remplacé au J12bis.** Cet asset saisi en unités d'os a servi de contournement une
      journée. Une fois l'échelle réparée, la **génération automatique remarche** (11 rayons
      distincts au lieu du plancher `0.505`) : l'asset a été **régénéré** et a repris le nom
      `PHYS_Enemy_Grunt`. La version en unités d'os a été **supprimée** le soir même.
- [x] **Test manche en main** : dissolve **et** ragdoll validés par Louis le 2026-08-21
      → *« le dissolve est nickel »*, puis *« tout fonctionne parfaitement au niveau du ragdoll »*

#### J12bis — réparation d'échelle du Grunt  *(2026-08-21, cf. `Docs/Journal/2026-08-21_J12bis_Echelle_Grunt.md`)*

- [x] **`SK_Enemy_Grunt` ré-exporté à 360 uu natifs**, plus aucune échelle sur les os
      (`UnitScaleFactor = 1`, zéro nœud hors échelle). 7 FBX régénérés et vérifiés octet par octet
      contre git : 102 courbes de translation exactement ×200, 201 courbes de rotation inchangées.
- [x] **Réimporté** — mesh, squelette et 6 animations. ⚠️ En `Reimport With New File` uniquement :
      `Reimport` relisait une source périmée **en sauvegardant quand même** (`12_PIEGES §5.86`).
- [x] **`Enemy_MeshScale` 2 → 1**, `HeadHitbox` doublée (`43 → 86`, `Z 158 → 316`) pour que la
      géométrie en monde soit **identique** — vérifié sur acteur : pieds `Z−180`, hitbox `Z+222`.
      → **Dette R3 payée le soir même** : les 6 valeurs de silhouette sont sorties des littéraux
      du graphe vers `PDA_EnemyData` (catégorie `Silhouette`), donc per-archétype. Vérifié par
      mesure : `capsuleRadius = 71` sur le DataAsset -> l'acteur lit `71`.
- [x] **`PHYS_Enemy_Grunt` régénéré** — 16 corps, 15 contraintes, limites angulaires par type
      d'articulation (`07_TUNING §13`), valeurs en uu. L'ancien (21 corps, unités d'os) supprimé.
- [x] **Impulse de mort** — `BP_EnemyBase.ApplyDeathImpulse`, `Death_ImpulseFromDamage = 900 uu/s`
      dans la direction `−HitNormal`. Demandé par Louis, validé en jeu.
- [x] **Notification de score par interface** — `BPI_ScoreEvent.NotifyScoreEvent(EventType, ScorePoints, Source)`
      (`D68`), créée à la main par Louis (aucun outil ne fait une Blueprint Interface, `12_PIEGES §5.16`,
      ni un paramètre typé enum, `§5.2` — revérifié ce jour, toujours vrai).
      → `NotifyKillScore` lit `S_DamageInfo.Type` (`D69`) et route les 7 valeurs de `E_DamageType` :
      `LaserHeadshot → Headshot`, `Melee → MeleeKill`, `WallSlam → WallSlamKill`, le reste → `Kill`.
      → `GS_Overdrive` implémente l'événement et appelle `AddKillScore`.
      → **Validé en jeu par Louis, les 4 types de kill produisent le bon libellé.**
      → ⏳ `EventType` est transporté mais **pas encore consommé** : le multiplicateur de style de
      `§14` n'existe pas. C'est le point d'accroche, volontairement laissé nu (R2).
- [ ] **Shooter et Tank** : ils partagent `SKEL_Enemy_Humanoid`, donc ils héritent de la réparation.
      Leurs 6 clips sont **déjà à l'échelle dans le `.blend`** mais **jamais exportés** — à faire au J13.
      → ✅ **Les 6 clips sont exportés** (2026-08-21) : `Art_Source/Shooter/` et `Art_Source/Tank/`.
      **La dette du J12bis est soldée** — les 12 clips du `.blend` existent désormais tous en FBX.

### J13 — Grunt & Shooter
- [x] **Mesh du Shooter** — `SK_Enemy_Shooter`, 1688 tris, `60,2 × 114,9 × 360 uu`, ratio L/H **0.319**
      (fiche `SPEC_ART_DIRECTION §9.3` : 0.32). Bras droit remplacé par un canon en 7 pièces skinnées
      sur `upperarm_r`/`lowerarm_r`/`hand_r`, visière en **fente horizontale**, ambre **sur le canon
      uniquement**. Export FBX + les 3 clips `A_Shooter_*` → `Art_Source/Shooter/`.
      → Valeurs de silhouette dérivées dans `07_TUNING §13`, à poser dans `DA_Enemy_Shooter` au J13.
      → ✅ **Importé dans UE le 2026-08-21** par Louis (`Enemies/Shooter/`), **vérifié par mesure** :
      squelette = `SKEL_Enemy_Humanoid` **partagé** (mesh **et** les 6 clips), bounds
      `60,2 × 114,9 × 360 uu` — identiques au relevé Blender au centième. 3 matériaux assignés
      (`MI_Enemy_Panel` / `_Body` / `_Emissive`) et **les 7 assets sauvés sur le disque** : ils
      n'existaient qu'en mémoire (`12_PIEGES §5.95`).
      → ⏳ Restent : `BP_Enemy_Shooter`, `DA_Enemy_Shooter`, `PHYS` (celui du Grunt est réutilisable).
- [x] **Mesh du Tank** — *travail d'art en avance, demandé par Louis.* `SK_Enemy_Tank`, 2200 tris,
      `94 × 180 × 360 uu` natifs → **`135 × 259 × 518` en jeu** (`MeshScale 1.44`), ratio L/H **0.500**.
      Épaulières en trois couches, plastron clair, jupe blindée, poings de slam, bottes, genouillères,
      **cœur pulsant dorsal** (`OD_Amber_Heat`) = le point faible. Visière à **trois émissifs**.
      → Export FBX + les 3 clips `A_Tank_*` → `Art_Source/Tank/`. **Pas importé dans UE.**
      → ✅ **Importé dans UE le 2026-08-21**, par outil (`SkeletalMeshTools.import_file` depuis
      `Art_Source/`, donc **aucun FBX de mesh déposé dans `Content/`**). Vérifié par mesure :
      squelette `SKEL_Enemy_Humanoid` partagé, **un seul asset produit** (pas de squelette dupliqué),
      bounds `94 × 180 × 360 uu` — identiques au relevé Blender, 34 os, 5 sections.
      → **`MI_Enemy_Plate`** (`OD_Grey_Deep`) et **`MI_Enemy_Heat`** (`OD_Amber_Heat`, émissif **10**,
      soit plus que la visière à 6 : le point faible doit gagner le regard) créés à partir de
      `M_Toon_Enemy` ; les 5 slots sont assignés.
      → **`PHYS_Enemy_Tank`** généré depuis le mesh : **19 corps, 18 contraintes, rayons tous
      distincts** (43,4 · 23,7 · 49,0 · 12,2 · 17,7 · 36,4) — le témoin du J12bis, des rayons
      identiques auraient signalé une échelle cassée.
      → ✅ **Socket `back` posé** sur `spine_05` à `(0 · 4 · −41)`, porté par le mesh et non par le
      squelette (seul le Tank a un point faible). ⚠️ **Reste à confirmer d'un regard** qu'il tombe
      sur l'octogone ambre (`07_TUNING §13`).
      → ⏳ Les **5 clips** attendent la popup de Louis — `12_PIEGES §5.52` : aucun outil n'importe
      un FBX d'animation seule.
- [x] **Locomotion propre au Shooter et au Tank** — 5 clips neufs, les 3 partagés ayant été écrits
      pour le Grunt : `A_Shooter_Idle` (canon en basse-prête, posture asymétrique au repos),
      `A_Shooter_StrafeL` / `_StrafeR` (le repositionnement latéral d'`Acquire`), `A_Tank_Idle`
      (72 f, le cycle le plus lent du jeu), `A_Tank_Walk` (foulée courte, roulis, poids).
      → **Les deux archétypes ont désormais un clip par état de leur StateTree.** Le Tank n'a pas
      de course, et n'en aura pas.
      → Contrôlés : coudes et genoux dans le bon sens (`§5.48`), boucles fermées au bit,
      contact au sol **exact sur les deux idles** et plus serré que `A_Enemy_Walk` sur la marche.
      → ⚠️ **`A_Tank_Walk` implique 136 uu/s contre `MoveSpeed 250`** — arbitrage dans `07_TUNING §13`.
- [~] **`BP_Enemy_Grunt` + FSM** — *écrite, câblée, compilée ; **jamais exécutée***
      (cf. `Docs/Journal/2026-08-21_J13_FSM_Grunt.md`)
      → **`E_EnemyState`** — 6 entrées **génériques pour les 3 archétypes**
      (`Dormant · Engaged · Windup · Attack · Recover · Dead`), saisi à la main par Louis (`§5.2`).
      Créé dans `Core/Enums/` **sur une consigne erronée de ma part**, déplacé vers `Data/Enums/`
      le jour même : **c'est Louis qui a repéré l'anomalie.**
      → **`BP_EnemyBase.UpdateAI(DeltaSeconds)`**, 73 nœuds, **un seul** `SwitchEnum` :
      `Engaged` (ligne droite) → `Windup` 0.4 s **figé**, direction **mémorisée à l'entrée** →
      `Attack` `LaunchCharacter` 1800 uu/s **sans correction** (on esquive latéralement) →
      `Recover` 0.5 s, la fenêtre de punition.
      → Câblée `EventTick → UpdateAI → UpdateDissolve` **par insertion** (`§2.34`), chaîne relue
      **aux pins** et non au DSL (`§5.71`). Le dissolve du J12 n'a pas été touché.
      → **`ApplyEngagedAI`** — fonction **neuve** appelée en queue de `SetEngaged`, qui contient des
      accesseurs de variables et ne devait donc pas être réécrite (`§5.71`). Elle allume le tick,
      pose `CurrentState` et assigne `AttackTarget`. Garde `IsDead → return` en première ligne :
      sans elle, un désengagement post-mortem couperait le tick **pendant le dissolve**.
      → 💀 **`bStartWithTickEnabled` était à `false`** — le tick n'était allumé que par `Die()` pour
      le dissolve (J12). `UpdateAI` était branchée sur un événement **qui ne part jamais** : Grunt
      immobile, FSM correcte, et un diagnostic qui serait allé chercher le bug au mauvais endroit.
      **Trouvé par mesure AVANT le playtest**, pas après un « ça ne marche pas » — c'est `R12`.
      → **D71 — le Grunt chasse en ligne droite, pas par `MoveToActor`.** Le sandbox n'a **aucun
      NavMesh** (mesuré : `find_actors` ne rend qu'`AbstractNavData-Default`) ; un `MoveToActor`
      n'aurait rien fait, **sans erreur** (`§6.24`). Le pathfinding est une affaire de level design,
      il revient au J15.
- [x] `BP_Enemy_Shooter` + ~~StateTree~~ **FSM Blueprint** + `BP_EnemyProjectile`
      → **`BP_EnemyProjectile`** — composant `Core` (sphère 25 uu) + `FlightDirection` / `Speed` /
      `Damage` / `SpeedPenaltyPercent`. Vol par **`SphereTraceByChannel` explicite**, pas par sweep :
      la racine est un `DefaultSceneRoot` sans collision, donc `SetActorLocation(bSweep)` ne balayait
      **rien** et les projectiles traversaient les murs (`§6.29`).
      → **`BP_Enemy_Shooter` + `DA_Enemy_Shooter`** (PV 80, portée 4000, cadence 1.1 s, projectile
      5000 uu/s), 3 acteurs posés. Le Shooter **ne s'approche plus** : `UpdateAI` ne déplace l'ennemi
      que si `dist > AttackRange`, ce qui sert son fantasme de mine spatiale.
      → **Visée 3D + prédiction** — `ComputeAim()` vise `PosJoueur + Vitesse × AimLeadFactor × tempsDeVol`.
      `AimDirection` porte le Z (le Shooter ne touchait qu'à l'horizontale) ; `AttackDirection` reste
      aplatie pour la charge du Grunt. **Renverse `SPEC_ENEMIES §5`**, sur arbitrage de Louis au
      playtest — encadré dans la spec, `AimLeadFactor = 0` restaure l'ancien comportement.
      → **Socket `muzzle`** sur `hand_r`, à `(0,0,0)` : le décalage se fait **dans l'axe de visée en
      espace monde** (`MuzzleForwardOffset`), pas en local d'os dont l'orientation était inconnue.
      → **Tir découplé de l'entrée d'état** : `TickAttack` déclenche à `AttackFireDelay` dans
      l'animation, une seule fois (`bHasFiredThisAttack`).
- [x] **Sphère de contact du Grunt** — la charge inflige enfin `AttackDamage` + `−60 %` de vitesse
      (`07_TUNING §10`, melee), rayon `CapsuleRadius + 55`, **une seule touche par charge**.
      Le mouvement de la charge existait depuis le matin, la sphère jamais : le Grunt traversait
      le joueur sans effet. Relevé par Louis.
- [x] **Santé du joueur — hors ligne J13, mais c'est le déblocage du Test 5**
      → `BPC_Health` ajouté à `BP_PlayerCharacter` (100 pv), `TakeEnemyHit(Damage, Percent, Reason)`
      qui applique dégâts + `ApplySpeedPenaltyPercent` + `HurtSFX` (slot exposé pour Louis).
      → 💀 **`ApplySpeedPenaltyPercent` était morte** : elle n'écrivait que la variable
      `HorizontalSpeed`, jamais la vélocité du CMC. **Exactement la famille `D40` / `AddSpeedGain`** —
      la punition de `−45 %`, cœur du principe « erreur = perte de vitesse » du GDD, n'aurait rien
      fait. Réparée sur le motif d'`AddSpeedGain` (J7). Zéro appelant, donc zéro régression.
      → ⚠️ **Piège d'unité désamorcé au câblage** : `playerSpeedPenaltyPercent` vaut `45`, la fonction
      calcule `1 − Percent`. Passer 45 brut aurait **inversé la vitesse et l'aurait multipliée par 44**.
      Division par 100 au point de branchement (`§6.31`).
      → **`WBP_HealthBar`** (320×22, bas-gauche, `OD_Magenta_Player`, sans panneau conformément à
      `SPEC_UI_HUD §116`), créée par le joueur au `BeginPlay`.
      ⚠️ **Dette assumée** : contourne l'architecture `WBP_HUD` de `SPEC_UI_HUD §184` (le HUD est censé
      être le seul à connaître le joueur) — `WBP_HUD` n'existe pas encore. À recâbler quand il arrivera.
      → **D72 — pas de `ProjectileMovementComponent`** : aucun outil MCP n'ajoute un composant
      non-géométrique, et à gravité 0 / homing 0 / vitesse constante (`SPEC_ENEMIES §5`) il
      n'apporte rien qu'un `SetActorLocation` balayé ne fasse.
      → **D73 — pas de driver à fonctions surchargées.** Rien ne garantit qu'un outil sache créer
      une *surcharge* de fonction dans un Blueprint enfant, et le découvrir après avoir tout
      construit dessus coûterait la session. La distinction passera par **`bAttackIsProjectile`**.
- [x] `DA_Enemy_Grunt` — **8 clés neuves** sur `PDA_EnemyData` : `AttackWindupTime` `AttackDuration`
      `AttackRecoverTime` `ChargeSpeed` `ProjectileSpeed/Radius/LifeTime` `bAttackIsProjectile`,
      toutes **per-archétype**. Valeurs du Grunt posées et **relues** : `0.4 / 0.35 / 0.5 / 1800`.
      → 🔴 Les 7 premières ont été créées **sans `Instance Editable`** : absentes du DataAsset, donc
      **ne pilotant rien** (`§6.24`). Trouvé en relisant `DA_Enemy_Grunt` au lieu de faire confiance
      au `null` d'`add_variable`. Corrigé avant tout usage.
      → 3 clés neuves documentées `[À CALIBRER]` dans `07_TUNING` : `Grunt_ChargeSpeed`,
      `Grunt_ChargeDuration`, `Enemy_AttackRecoverTime`.
- [x] `DA_Enemy_Shooter`
- [x] **Test** : un projectile est évitable à 3000 uu/s (Test 5) → ✅ **VALIDÉ par Louis le
      2026-08-22**, manche en main : *« je viens de tester, c'est good pour moi »*.
      → **Tests 3 et 5 validés en même temps**, ce qui fait **passer la 🚦 GATE SEMAINE 2**
      (`10_DEFINITION_OF_DONE §3`). La semaine 3 est débloquée.
      → ⚠️ Gate passée **sans une partie du juice** : `HurtSFX` non branché, ni flash ni shake à
      l'encaissement. Elle porte sur la mécanique ; le J14 vient par-dessus.
- [x] **Validé manche en main par Louis le 2026-08-21** : mouvement, orientation, animations,
      charge du Grunt, tir du Shooter, impacts, barre de vie. *« ok c'est parfait »*, *« c'est good
      sur tes modifs »*. Les correctifs de la soirée sont venus de **ses** retours successifs, pas
      d'une relecture de graphe.
- [ ] ⚠️ **Sonde d'ordre d'enum obligatoire avant tout playtest** (`§5.89`) : les entrées d'un
      `UserDefinedEnum` ne se lisent par **aucun outil** (`Names` et `DisplayNameMap` illisibles,
      mesuré au J13). L'ordre des 6 entrées est **déclaré par Louis, pas prouvé** — une inversion
      ferait partir la FSM dans le mauvais état **en silence**.

### J14 — Premier passage de juice

> ✅ **VALIDÉ MANCHE EN MAIN par Louis le 2026-08-22**, en trois passes successives :
> *« c'est good »* (faisceau), *« j'entends bien le son »* (encaissement), puis sur l'ensemble
> caméra / vignette / chaleur : *« le reste fonctionne bien, le camera shake la vignette rouge
> quand on prend un hit et tout ce que tu m'as fait me paraît good »*. Les speed lines ont demandé
> **une itération** — *« elles sont toutes identiques, bien droites bien alignées, faudrait un peu
> de randomisation, qu'on capte que c'est de l'air »* → 5 clés de jitter par trait, validées ensuite.
> **C'est ce qui autorise le commit (R10).**
>
> ⚠️ **Le J14 n'est PAS terminé.** ~~Restent hors de ce lot : les 5 systèmes Niagara
> (`NS_LaserImpact`, `NS_Muzzle`, `NS_Headshot`, `NS_EnemyDeath`, `NS_Dash`)~~ **→ faits au J14b,
> voir plus bas.** Restent : les 4 boucles audio
> (`S_Slide_Loop`, `S_WallRide_Loop`, `S_Wind_Loop` ×2 — elles exigent un `AudioComponent`
> persistant avec fondus, chantier à part entière), `S_Dash_Ready`, et les 2 WAV à resynthétiser
> relevés au J11 (`S_WallRide_Enter`, `S_Jump`).
>
> 🔧 **Geste manuel de Louis** : les clés de `CF_FOVBySpeed` ont été saisies à la main —
> aucun outil ne crée ni n'écrit un `CurveFloat` (`12_PIEGES §5.114`), même famille que les enums.
> **Recalibrées au J14d** en `(0→0) (1800→0) (3000→25)` sur la croisière réelle mesurée.
>
> ✅ **Deux dettes ouvertes, SOLDÉES au J14f** (2026-08-24) :
> 1. ~~**`NS_LaserBeam` tourne sur un ruban ADDITIF** (`DefaultRibbonMaterial`). C'est le piège
>    `§5.126` — celui-là même qui a été corrigé pour les 5 autres systèmes en créant `M_VFX_Unlit`.~~
>    → **`M_VFX_Beam` créé, renderer réassigné.** Voir J14f.
> 2. ~~**Deux valeurs linéaires concurrentes pour `OD_Magenta_Player`** cohabitent dans la doc :
>    `(0.910, 0.200, 0.431)` (HEX ÷ 255) contre `(0.807, 0.033, 0.156)`.~~
>    → **Arbitrage tranché : la palette gagne.** Les 3 porteurs sont alignés. Voir J14f.

- [x] **Dette J8 SOLDÉE** *(2026-08-22)* : `NS_LaserBeam` remplace la ligne de debug.
      → **`NS_LaserBeam`** (`VFX/Niagara/`) créé par outil à partir du template moteur
      **`Templates/Emitters/StaticBeam`** — le seul dont les positions sont **figées à l'émission**,
      ce que `SPEC_COMBAT §2` exigeait littéralement. `bLocalSpace = false` (World Space) était déjà
      le défaut du template, **vérifié et non supposé**. `Absolute Beam End` était à `false` : corrigé.
      → **4 paramètres utilisateur** : `BeamStart` / `BeamEnd` (`Vector3f` — le module attend un
      `Vector`, **pas** un `Position` : sondé avant écriture), `BeamColor`, `BeamWidth`.
      Boucle `Once`, `Loop Duration` et `Lifetime` à **0.35 s**. Compilation Niagara : **0 erreur,
      0 warning**, 4 infos de version dismissables.
      → **`PlayFireFX` refaite par chirurgie de nœuds, pas par réécriture DSL** : `read_graph_dsl`
      rendait un `select` ambigu sur `BreakHitResult`, et la fonction porte la logique SFX validée
      manche en main au J8. Les 3 `Set` du faisceau sont remplacés par
      `SpawnSystemAtLocation → 4 × SetNiagaraVariable`, en **réutilisant** les deux sources de
      données existantes (`GetWorldLocation(Muzzle)` et le `Select` impact/`TraceEnd`).
      **19 → 23 nœuds**, recompté ; les deux `PlaySound` sont intacts.
      → **Tick supprimé** : `EventTick`, la fonction `UpdateBeam` et les **10 variables** de debug
      n'existent plus. `PrimaryActorTick.bStartWithTickEnabled` repassé à **`false`**, relu sur le CDO.
      → ⚠️ `Scale` du `SpawnSystemAtLocation` posé explicitement à `(1,1,1)` : le défaut du pin est
      `(0,0,0)`, qui rend le système **invisible sans aucune erreur** — famille `12_PIEGES §6.18`
      (« un défaut de pin n'est pas une valeur neutre »).
      → **En attente du playtest de Louis (R8 / R10).**
- [-] **FOV dynamique + `CF_FOVBySpeed`** — *fait, sauf les 3 clés de la courbe* *(2026-08-22)*
      → **`BP_PlayerCameraManager`** (`Player/Blueprints/`, parent `PlayerCameraManager`) créé et
      branché par `PC_Overdrive.PlayerCameraManagerClass`. `BlueprintUpdateCamera` est le **seul
      Tick caméra du projet** : `ResolveCache` → `UpdateSpeedAdditive` → `UpdateDashAdditive` →
      `ApplyFinalFOV`. `FinalFOV = PlayerFOV + SpeedAdditive + DashAdditive`, tous additifs,
      vitesse **horizontale seule** (`VectorLengthXY`), interp **asymétrique** (descente ×
      `FOV_InterpDownScale`, clé **créée au J14** — la spec la décrivait sans la nommer).
      → **Le FOV kick du dash a migré (`D73`) sans être retuné** : les 5 nœuds de décroissance de
      `BPC_Dash.UpdateFOV` sont **intacts**, seuls les **4 nœuds qui écrivaient la caméra** ont été
      supprimés (**9 → 5**, les 16 autres graphes de `BPC_Dash` recomptés inchangés). Le camera
      manager lit `FOVKickCurrent`. **Écrivain unique du FOV vérifié par balayage des 41 Blueprints**
      de `/Game/OVERDRIVE` : plus aucun autre nœud ne touche `FieldOfView`.
      → ⚠️ **Déviation assumée** : `BlueprintUpdateCamera` retourne **`false`** et écrit le FOV sur
      le `CameraComponent`. Retourner `true` court-circuite `CalcCamera`, donc
      `UCameraComponent::GetCameraView` — le **seul** endroit du moteur qui synchronise
      `bUsePawnControlRotation`. Le dash aurait **perdu son pitch** (`D37`), et les paramètres
      first-person de la caméra (82° / scale 0.6) auraient sauté. Source moteur lue **avant**
      d'écrire ; détail et condition de sortie dans `SPEC_CAMERA_JUICE §2.3`, piège `12_PIEGES §6.32`.
      → **Vérifié EN PIE, pas supposé** : le `BP_PlayerCameraManager_C` existe bien dans le monde de
      jeu, `CachedCamera` → `FirstPersonCamera` et `CachedDash` → `Dash` du pawn, et
      `FirstPersonCamera.fieldOfView = 100.593 = PlayerFOV (100) + SpeedAdditive (0.593) +
      DashAdditive (0)`. La formule s'applique bien sur la vraie caméra.
      → 💀 **`CF_FOVBySpeed` existe mais ses 3 clés sont À SAISIR PAR LOUIS** : aucun outil ne crée
      un `CurveFloat` ni n'écrit `FloatCurve` (`12_PIEGES §5.114`). L'asset a été **dupliqué** de
      `/Engine/Tutorial/ContentIntroCurve` pour que la référence soit câblée — il porte donc encore
      les clés de cette courbe, et c'est exactement ce que dit le `0.593` mesuré à vitesse nulle.
      Valeurs à saisir : `07_TUNING §16`.
      → **En attente du playtest de Louis (R8 / R10). Rien n'est commité.**
- [-] Camera tilt, camera shakes `CS_*` — **1 shake sur 5 fait** *(2026-08-22)*
      → **`CS_TakeDamage`** (`Player/Blueprints/Shakes/`, parent `LegacyCameraShake`) : 0.30 s,
      Perlin, rot 1.6/1.2/1.0 à 12/10/8 Hz, loc 4/4/3 uu, blend-out 0.18. Valeurs relues **après
      recompilation** sur le CDO (protocole `12_PIEGES §5.25`).
      → Trois valeurs **manquaient dans la spec** et ont été tranchées + documentées dans
      `07_TUNING §16` : blend-**in** (0.0, l'impact doit frapper frame 0), fréquences de
      **translation** (recopiées sur la rotation du même rang), et l'**anti-cumul**
      (`bSingleInstance = true`, faute de `BP_PlayerCameraManager`).
      → Déclenché par **`BP_PlayerCharacter.PlayDamageFeedback`**, appelée en fin de
      `TakeEnemyHit` (**7 → 8 nœuds**, insertion d'un seul nœud par chirurgie ; les 3 appels du J13
      sont intacts). Scale = `ShakeTakeDamage` (0.8, `Instance Editable`), **relu 0.8 sur le pawn
      en PIE**.
      → **Restent `CS_LaserFire`, `CS_Headshot`, `CS_MeleeHit`, `CS_HardCollision`**, et le camera
      tilt entier.
- [x] **Flash écran rouge à l'encaissement** *(2026-08-22)*
      → **`WBP_DamageFlash`** (`UI/HUD/`) : `Image` plein écran `OD_Red_Danger` (**linéaire**,
      `12_PIEGES §5.31`), alpha 0.25, palier 0.08 s, fondu 0.15 s. Fondu piloté par le `Tick` du
      widget — patron **`D66`** de `WBP_Hitmarker`, recopié, pas réinventé.
      → ⚠️ **Déviation de `SPEC_CAMERA_JUICE §9`** : widget UMG au lieu d'un blendable de
      post-process. Motif, contrat visuel tenu, coût et **condition de sortie** écrits dans un
      encadré dédié de `SPEC_CAMERA_JUICE §9`. `ZOrder = −10` → le flash passe **sous** le HUD,
      comme le ferait le post-process qu'il remplace.
      → Porté par `PC_Overdrive` (`SetupDamageFlash` au `BeginPlay`, **12 → 13 nœuds**) et
      déclenché par `PC_Overdrive.NotifyPlayerDamaged()`.
      → **Vérifié EN PIE, pas supposé** : widget valide sur le PC en jeu, 4 clés de tuning aux
      bonnes valeurs (pas de naissance à zéro, `§5.27`/`§5.34`), et surtout le flash **capté en
      cours de fondu** — `Elapsed = 0.125` → `RenderOpacity = 0.175`, soit exactement
      `0.25 × (0.23 − 0.125)/0.15`. Échantillon suivant : `Elapsed = 0.25` → `Collapsed`.
      → **Le SHAKE, lui, n'est pas mesuré** : aucune propriété d'introspection ne liste les shakes
      actifs d'un `PlayerCameraManager`. Seuls l'asset et le graphe sont vérifiés. **À juger manche
      en main (R8 / R10).**
- [ ] `NS_LaserImpact`, `NS_Muzzle`, `NS_Headshot`, `NS_EnemyDeath`, `NS_Dash`
- [ ] SFX placeholder sur toutes les actions P0
      → **largement fait au J11** : 30 des 50 WAV câblés. Restent les **4 boucles**
      (`S_Slide_Loop`, `S_WallRide_Loop`, `S_Wind_Loop` ×2 — exigent un `AudioComponent` persistant
      avec fondus, `SPEC_AUDIO §8.3 r4`, et le vent un volume piloté par la vitesse) et
      `S_Dash_Ready` (pas de dispatcher de recharge sur `BPC_Dash`).
      → ⚠️ **2 échantillons à resynthétiser**, relevés par Louis manche en main le 2026-08-21 :
      **`S_WallRide_Enter`** (« il sonne pas bien » — l'accroche ne s'entend pas) et **`S_Jump`**
      (« trop fort / sec et aigu », alors que sa fiche dit « attaque douce », −8 dB).
      Détail dans l'encadré « Retours de playtest » de `SPEC_AUDIO §5`.
- [x] **`MPC_Global` + speed lines — posé le 2026-08-22, ⏳ NON JOUÉ (R10)**
      → **`Content/OVERDRIVE/Art/Materials/MPC_Global`** : les **12 paramètres** de
      `08_DATA_SCHEMAS §6` créés, défauts dans `07_TUNING §16`.
      → **`PlayerSpeed01` écrit par `BPC_MovementState`**, timer **20 Hz** (`StartSpeedFXTimer` +
      `PushSpeedToMPC`), **jamais en Tick**. L'`EventTick` du composant est **intact** : 37 → 38
      nœuds dans l'`EventGraph`, le seul ajout étant l'appel au démarrage du timer.
      → **`Content/OVERDRIVE/Art/PostProcess/PP_SpeedLines`** : 32 expressions, `OD_Navy_Ink`,
      `Multiply`, centre transparent, `After Tonemapping`, priorité 50. Enregistré comme blendable
      par `BP_PlayerCameraManager.RegisterBlendables()`.
      → **Mesuré en PIE** (sonde `DbgSpeed01` posée puis retirée, recomptage 6 → 7 → 6) :
      `PlayerSpeed01 = 0` à l'arrêt avec les seuils réels, `= 1` avec des seuils forcés. Le timer
      part et la formule calcule. **Le rendu à l'écran n'a été vu par personne** — `CaptureViewport`
      ne rend pas la vue de jeu (`12_PIEGES §5.117`).
      → ⚠️ **Deux contradictions de doc signalées, pas contournées** (`SPEC_VFX §3.1`) : le
      `FInterpTo` de lissage n'est pas implémenté (la formule officielle est un `Clamp` sec), et
      `CF_SpeedLinesBySpeed` n'existe pas. **Les deux attendent l'arbitrage de Louis.**
      → 🔁 **Itération 2 le 2026-08-22, ⏳ NON JOUÉE** — retour de Louis : *« les lignes font un peu
      trop propre, elles sont toutes identiques »*. **Randomisation par trait** : `PP_SpeedLines`
      passe de **32 à 79 expressions**. Un identifiant de trait (`Floor` de l'argument du `Frac`
      existant) alimente **5 hash décorrélés** qui font varier le **rayon de départ** (longueurs
      inégales), l'**épaisseur**, l'**opacité**, le **décalage angulaire** et la **vitesse de
      défilement**. 5 clés neuves dans `07_TUNING §16` ; **les cinq à `0` redonnent exactement le
      rendu précédent** (vérifié : 14 400 échantillons, écart max `0.0`). Aucun autre asset touché.
- [x] **✅ Dette J9 SOLDÉE le 2026-08-22 — `MPC_Global.HeatRatio` / `OverheatActive`**
      → couper le J9 sur ce point était volontaire : écrire dans une collection que **aucun matériau
      n'échantillonne** est le piège `12_PIEGES §6.24`.
      → **Les deux moitiés sont livrées.** Écriture : `BPC_Heat.PushHeatToMPC()` appelée en fin de
      `CommitHeat`, **juste après `PushToHeatBar`**, même chaîne d'exec, sans branche (13 → 14 nœuds).
      Lecture : `M_Weapon_Base` échantillonne les deux paramètres et fait virer la bande émissive
      `EmissiveColor → OD_Amber_Heat`, puis clignoter en `OD_Red_Danger` (`SPEC_ART_DIRECTION §6.4.3`).
      → **Prouvé que le matériau résout bien le paramètre**, pas seulement qu'il compile : sonde à
      nom bidon → *« CollectionParameter has invalid parameter »* ; nom correct → compilation propre.
      → ⚠️ **L'aspect (montée ambre, clignotement) n'a été vu par personne.** À juger manche en main.
- [x] **🚦 GATE SEMAINE 2 — PASSÉE le 2026-08-22** (`Docs/10_DEFINITION_OF_DONE.md §3`)
      → **Tests 3, 4 et 5 validés manche en main.** Test 4 au J10bis/J11 (hitmarker, hit-stop, son
      de headshot), Tests 3 et 5 au J13 dès que les ennemis ont su attaquer et le joueur encaisser.
      → **Ce qui a fait basculer la gate** : avant le J13 l'ennemi était une cible immobile — on ne
      pouvait pas *perdre*. Le Grunt qui charge et le Shooter qui anticipe rendent l'arrêt coûteux,
      et la perte de vitesse rend l'erreur lisible sans jamais tuer d'un coup (GDD §15).
      → ⚠️ **Passée avant le juice du J14**, qui reste entièrement à faire : `S_Player_Hurt` non
      branché, ni flash ni shake à l'encaissement, 4 boucles audio muettes, dette `NS_LaserBeam`
      du J8 non soldée. La gate porte sur la **mécanique** — Louis l'a jugée suffisante en l'état.
      → **La semaine 3 (vertical slice) est débloquée.**

### J14b — Les 5 systèmes Niagara de combat et de mouvement

> ⏳ **NON JOUÉ.** Tout ce qui suit est vérifié dans l'éditeur — compilation Niagara, `GetStackIssues`,
> relecture de chaque input écrit, recomptage de nœuds, valeurs relues sur les CDO **et** sur les
> templates d'instance, graphe de dépendances, tailles sur disque. **Aucune de ces preuves ne dit
> qu'un pixel s'affiche** (`R12`, `12_PIEGES §5.117`). Commit en attente du retour de Louis (`R10`).

- [x] **Socle VFX — `M_VFX_Unlit` + `MI_VFX_Ring` + `MI_VFX_Shard`** *(2026-08-23)*
      → **Créé parce que la mesure l'a imposé** : `/Niagara/DefaultAssets/DefaultSpriteMaterial`, dont
      héritent tous les templates d'émetteur du moteur, est **`BLEND_Additive`** — donc **invisible**
      sur la ville blanche en plein jour (`SPEC_VFX §1.1` / `§7.1`). Les cinq systèmes auraient été
      parfaits dans le viewport Niagara (fond sombre) et absents en jeu. Piège `12_PIEGES §5.126`.
      → **23 expressions**, `BLEND_Translucent` / `MSM_Unlit` / `TwoSided`, usages Niagara cochés.
      Le **contour sombre** de `SPEC_VFX §5.3` est dans le master : un `Lerp(OutlineColor, couleur de
      particule)` piloté par un `SmoothStep` sur la distance UV. Il est donc gratuit sur tout système.
      → Paramètres et valeurs : `07_TUNING §16`. Ce que le master **n'a pas** (switch `bAdditive`,
      formes `Star`/`Streak`, `Flicker`) est listé dans `SPEC_VFX §7` — aucun n'était nécessaire.
- [x] **Les 5 systèmes** *(2026-08-23)* — `VFX/Niagara/`, tous **CPU Sim**, `Once`, `AutoDestroy`,
      0 erreur / 0 warning à `GetSystemCompileState` **et** `GetStackIssues`.
      → `NS_Muzzle` (`Flash`+`Shards`) · `NS_LaserImpact` (`Ring`+`Shards`) · `NS_Headshot`
      (`Core` navy + `Ring` + `Shards`) · `NS_EnemyDeath` (`Ring` ambre + `Shards` navy, gravité
      −980) · `NS_Dash` (`Ring`+`Shards`). Templates : `Systems/MinimalLightweight` pour le système,
      `Emitters/SimpleSpriteBurst` et `Emitters/OmnidirectionalBurst` pour les émetteurs.
      → **Toutes les durées, couleurs, tailles et quantités viennent de `SPEC_VFX §2`**, reportées
      dans `07_TUNING §16`. Couleurs en **valeurs linéaires** des tokens de `PALETTE.md` et exposées
      en **User Parameters** (`MainColor`, `CoreColor`, `MainSize`, `ShardCount`) : aucune couleur en
      dur, ni dans le système, ni dans le matériau, ni dans un Blueprint.
      → **Noms divergents du catalogue `SPEC_VFX §2`, assumés** : table de correspondance ajoutée
      dans la spec. Deux fusions (`Impact_Surface`+`Impact_Enemy`, `Death_Shatter`+`Death_Ring`).
      **`NS_Dash_Trail` n'est pas fait** — le ruban attaché est un autre chantier.
- [x] **Câblage — 4 graphes, chirurgie pure, recomptés** *(2026-08-23)*
      → `BP_LaserWeapon.ProcessHit` **17 → 18** : `SetbLastShotWasHeadshot(bHeadshot)` inséré **en
      tête**, avant le moindre dégât. C'est `12_PIEGES §6.25` appliqué d'avance : `PlayFireFX`
      s'exécute **après** `ProcessHit`, donc sur un headshot létal l'acteur est déjà détruit et
      relire `IsHeadshot(Hit)` là-bas renverrait **faux sur le meilleur tir du jeu**.
      → `BP_LaserWeapon.PlayFireFX` **23 → 31** : `NS_Muzzle` à chaque tir, puis un `Branch` sur le
      booléen copié qui choisit `NS_Headshot` **ou** `NS_LaserImpact` au point d'impact. Les deux
      `PlaySound` et toute la chaîne du faisceau sont **intacts** (relus dans le DSL après écriture).
      → `BPC_Dash.StartDash` **37 → 41** : `NS_Dash` en fin de branche `bAccepted`, à
      `GetActorLocation(CachedCharacter)`. Aucun nœud existant modifié.
      → `BP_EnemyBase.Die` **34 → 36** : `NS_EnemyDeath` juste après le son de mort, en **réutilisant**
      le `GetActorLocation` déjà présent. Le ragdoll et le dissolve sont intacts.
      → ⚠️ **Le pin `Scale` des 3 nouveaux `SpawnSystemAtLocation` est posé explicitement à
      `(1,1,1)` et relu** : son défaut est `(0,0,0)`, ce qui rend le système invisible sans aucune
      erreur (famille `12_PIEGES §6.18`, déjà mordu au J14).
      → Les 6 Blueprints recompilés en **`warnings_as_errors`**, zéro warning.
- [x] **💀 Les défauts écrits à SIX endroits, pas un** *(2026-08-23)*
      → `12_PIEGES §5.27` disait « CDO **et** template d'instance ». La mesure du J14b a montré que
      c'était incomplet : un défaut posé sur le CDO d'un **parent** ne descend **ni** dans les CDO
      des sous-classes Blueprint, **ni** dans les instances déjà placées — et **recompiler l'enfant
      n'y change rien** (sonde discriminante : les deux enfants recompilés seuls restaient à `None`).
      → Écrits et relus : CDO de `BP_LaserWeapon` / `BPC_Dash` / `BP_EnemyBase` · le
      `ChildActorTemplate` `…_CAT` de l'arme · `Dash_GEN_VARIABLE` du composant · les CDO de
      `BP_Enemy_Grunt` et `BP_Enemy_Shooter` · les **7 ennemis placés** dans `L_Sandbox_Movement`.
      Avant écriture, **tous** valaient `None`. Nouvelle entrée `12_PIEGES §5.127`.
- [x] ✅ **Remonté à Louis, CORRIGÉ au J14f** (2026-08-24) :
      → **`NS_LaserBeam` tourne sur le ruban ADDITIF du moteur** (`DefaultRIbbonMaterial`) : même
      problème de lisibilité que celui corrigé pour les cinq autres. Asset explicitement hors périmètre
      de cette session, correctif = une ligne (`SetRendererData` vers un futur `M_VFX_Beam`).
      → **Deux valeurs linéaires concurrentes pour `OD_Magenta_Player`** dans la doc :
      `(0.910, 0.200, 0.431)` (`LaserDebug_LineColor`, `TargetDebug_HitSphereColor`, `NS_LaserBeam`)
      et `(0.806952, 0.033105, 0.155926)` (`Hitmarker_KillColor`, `SPEC_UI_HUD`, et les 5 systèmes du
      J14b). La seconde est la conversion sRGB→linéaire correcte que `PALETTE.md §8` impose ; la
      première est le HEX divisé par 255. **Le muzzle sera donc plus saturé que le faisceau.**
      Trancher : soit aligner le beam sur la valeur correcte, soit inscrire l'écart dans `PALETTE.md`.

### J14c — Les trois retours de Louis sur le J14b

> ✅ **Le J14b a été joué et validé** manche en main. Ce lot traite les trois retours qui en sont
> sortis. ⏳ **Le J14c, lui, n'est pas joué** : tout ce qui suit est vérifié dans l'éditeur, et
> **aucune de ces preuves ne dit qu'un pixel s'affiche** (`R12`, `12_PIEGES §5.117`).
> Commit en attente de Louis (`R10`).

- [x] **1 — `NS_Muzzle` reste accroché au pistolet** *(2026-08-23)*
      → `BP_LaserWeapon.PlayFireFX` : `Niagara|SpawnSystemAtLocation` **remplacé** par
      **`Niagara|SpawnSystemAttached`** sur le composant `Muzzle`, `LocationType = KeepRelativeOffset`,
      offset nul, **`bAutoDestroy = true`** (son défaut est `false` → composant attaché à vie).
      → 💀 **L'attache seule ne suffisait pas** : les deux émetteurs sont passés en
      **`bLocalSpace = true`**. Avec `false`, les particules restent simulées en espace monde et
      lâchent l'arme dès la frame suivante — le symptôme exact décrit par Louis. `12_PIEGES §5.133`.
      → Le calcul de `SPEC_VFX §2` (« ~3 uu de déplacement, sous le seuil de perception ») ne comptait
      que la **translation** ; c'est la **rotation du regard** qui rend le décrochage visible. La spec
      est corrigée et l'ancien raisonnement barré, pas effacé.
      → **`PlayFireFX` : 31 → 31 nœuds** (un supprimé, un créé), recompté avec `assert`. Les deux
      `PlaySound`, la chaîne du faisceau et le `Branch` headshot/impact sont **intacts** — relus
      pin par pin, tally des `type_id` sans doublon inattendu.
- [x] **2 — Le muzzle est plus petit** *(2026-08-23)*
      → `User.MainSize` **25 → 14** (≈ 56 %), le curseur reste exposé pour Louis.
      → Les `Shards` réduits du **même facteur** : taille 5–11 → **3–6 uu**, rayon 6 → **3.5**,
      vitesse 250–600 → **140–340 uu/s**. À l'ancienne vitesse ils parcouraient 25–60 uu en 0.10 s,
      soit une gerbe **plus large que le flash lui-même** : c'était l'essentiel du « trop imposant ».
      → Valeurs relues une à une ; `GetStackIssues` **0 erreur / 0 warning**, `GetSystemCompileState`
      `UpToDate`. Tout est dans `07_TUNING §16`.
- [x] **3 — `DEC_LaserScorch`, décal d'impact sur l'environnement** *(2026-08-23)*
      → `Content/OVERDRIVE/Art/Decals/DEC_LaserScorch` — `MD_DeferredDecal` / `BLEND_Translucent` /
      `MSM_DefaultLit`, **31 expressions, zéro texture**. Un **trou sombre** + **6 fissures radiales**
      procédurales (`Atan2 → Sin → Abs`). Il écrit `BaseColor` (`OD_Navy_Ink`) et `Roughness` : il
      **assombrit**, seule façon d'exister sur une ville blanche en plein jour (`PALETTE.md §1`).
      → **Uniquement sur l'environnement** : branché sur le pin **`CastFailed`** du
      `CastToBPI_Damageable` **déjà présent** dans `ProcessHit` — la ligne exacte de
      `SPEC_COMBAT §3.5`. Aucune seconde information inventée. Un ennemi implémente l'interface,
      donc le cast réussit et il ne reçoit **aucun** décal.
      → Orientation `MakeRotFromX(Hit.ImpactNormal)`, fondu de sortie par `SetFadeOut`.
      4 clés `Instance Editable` catégorie `FX` : `ScorchDecal`, `ScorchDecalSize (12,20,20)`,
      `ScorchLifeSpan 4.0 s`, `ScorchFadeDuration 1.5 s` (`07_TUNING §16`).
      → **Accumulation bornée et chiffrée** : `LifeSpan` fini → au plus `4.0 / 0.18 ≈ 22` décals
      vivants simultanément, quel que soit le nombre de tirs.
      → **`ProcessHit` : 18 → 27 nœuds**, chirurgie pure, `assert` + relecture de chaque pin.
      → Défauts écrits **et relus** sur le CDO **et** sur le `…_CAT` (`12_PIEGES §5.127`) ;
      `find_actors` confirme **zéro** instance de `BP_LaserWeapon` placée en niveau.
- [x] **4 pièges neufs consignés** *(2026-08-23)* — `12_PIEGES §5.130` à `§5.133` :
      un matériau qui échoue à compiler **en silence** sous Substrate (l'unique trace est le log) ·
      `connect_to_output` veut `MP_BaseColor` et pas `BaseColor` · `DecalSize (0,0,0)` et
      `DestroyOwnerAfterFade = true` dont le *owner* est le `WorldSettings` · `SpawnSystemAttached`
      sans `bLocalSpace` n'attache rien.

---

### J14d — Le knockback suit la vitesse, et le juice se recale sur la croisière RÉELLE

> ⏳ **Non joué.** Les deux lots partent de la **même mesure**, donnée par Louis manche en main le
> 2026-08-23 : *« 3000 uu/s c'est vraiment beaucoup, en moyenne j'ai l'impression de tourner aux
> alentours des 1900 2300 à peu près »*. Tout le J14 avait été calé sur des vitesses de **pointe**.
> Commit en attente de son retour (`R10`). **Une sonde reste dans le graphe** — cf. dernière ligne.

- [x] **1 — Knockback melee proportionnel à la vitesse du joueur (`D74`)** *(2026-08-23)*
      → Demande de Louis : *« si on le pousse à 1500 uu/s il part beaucoup moins loin qu'à 3000 »*.
      **Scope neuf**, validé par lui, spécifié nulle part auparavant.
      → `BPC_Melee.ApplyMeleeHit` : `ScaledNorm = Melee_Knockback × Clamp(Lerp(1, HSpeed/Ref, Influence), Min, Max)`,
      appliqué aux **deux axes horizontaux uniquement**. **`Z` n'est pas touché** — `Melee_KnockbackUp`
      et le `Lift` de `D64` sont hors de la chaîne du multiplicateur.
      → **`t_air` est donc rigoureusement inchangé**, ce qui fait tenir la règle `1/AirDrag ≥ t_air`
      de `D65` **par construction** : aucune des 5 valeurs de `D65` n'a bougé.
      → 4 clés `Instance Editable` catégorie `Melee` : `Influence 1.0` · `Ref 2000` · `MultMin 0.5` ·
      `MultMax 1.6` (`07_TUNING §12`). **`Influence = 0` restaure le comportement bit à bit** —
      c'est le contrôle de non-régression du `Melee_Knockback` validé sur 4 playtests.
      → Vitesse lue sur **`CMC.Velocity`** via `VectorLengthXY`, jamais sur un cache du
      `MovementState` (`12_PIEGES §6.12`).
      → **`ApplyMeleeHit` : 34 → 45 nœuds**, chirurgie pure (`create_node` + `connect_pins`), jamais
      de réécriture DSL. `assert` avant/après, tally des `type_id` (5 doublons, **tous attendus** :
      2 `BreakRotator`, 2 `BreakVector`, 2 `Clamp`, 3 `float*float`, 2 `Lerp`), et audit
      d'accessibilité en **deux temps** (`§2.2d`) : **45 vivants / 45, zéro nœud mort**.
      → Défauts écrits **et relus** sur le CDO **et** sur `BP_PlayerCharacter_C:Melee_GEN_VARIABLE`,
      puis **relus une troisième fois sur l'instance PIE** (`§5.42`) : `1 / 2000 / 0.5 / 1.6`.
      `find_actors` confirme **zéro** `BP_PlayerCharacter` posé en niveau — 2 porteurs, pas 4.
- [x] **2 — Speed lines recalées sur la croisière réelle** *(2026-08-23)*
      → `SpeedLines_StartSpeed` **2500 → 1900**, `SpeedLines_FullSpeed` **5000 → 3000**.
      → À 2100 uu/s les traits étaient à **zéro** : famille `12_PIEGES §6.24`, une clé parfaitement
      écrite qui ne pilote rien dans les faits. 5000 n'était atteint par aucune trajectoire du jeu.
      → Écrit sur le CDO **et** sur `MovementState_GEN_VARIABLE`, **relu sur l'instance PIE** après
      recompilation : `1900 / 3000 / 0.05`. Anciennes valeurs conservées à côté des neuves dans
      `07_TUNING §16` pour que le retour arrière soit trivial.
- [ ] **3 — `CF_FOVBySpeed` : table à saisir À LA MAIN par Louis** — clé 2 `1500 → 1800`,
      clé 3 `4000 → 3000`, tangentes aplaties. **Aucune tentative d'écriture** : aucun outil MCP
      n'écrit les clés d'un `CurveFloat` (`12_PIEGES §5.114`), et je ne peux pas non plus les
      **relire**. Table, justification chiffrée et comparatif avant/après : `07_TUNING §16`.
      Gain visé : un pic à 3000 uu/s donne enfin **+25° au lieu de +16°**.
- [x] **3 pièges neufs consignés** *(2026-08-23)* — `12_PIEGES §5.134` à `§5.136` :
      `create_node` **ne sait pas créer** les opérateurs arithmétiques promotables (`float*float`
      refusé alors que 3 exemplaires vivent déjà dans la fonction) — parade : `Lerp(0, X, α) = X × α` ·
      4 schémas d'outils aux paramètres indevinables · les composants se lisent `"None"` sur le CDO
      de l'hôte, il faut passer par `_C:<Nom>_GEN_VARIABLE`.
- [ ] ⚠️ **ÉCHAFAUDAGE EN PLACE — à retirer après le playtest.** 2 `PrintString` (`MULT` et `NORME`,
      12 s) en tête de `ApplyMeleeHit`, avec leurs 2 `ToString`. **45 nœuds réels + 4 de sonde = 49.**
      Ils répondent à une question que je ne peux pas trancher sans mesure : `UKismetMathLibrary::Lerp`
      clampe-t-il son `Alpha` ? Si oui, tout multiplicateur `> 1` serait silencieusement ramené à 1 —
      le knockback ne pourrait plus que **rétrécir**, jamais grandir, et le bug serait **à moitié
      invisible** (les multiplicateurs `< 1`, eux, marcheraient). Arbre de décision : journal du jour.

### J14e — L'audio du J14 : 2 échantillons refaits, les 4 boucles et `S_Dash_Ready` câblés

> ⏳ **Non joué, et je ne peux pas l'écouter** (R8). Tout ce qui suit est mesuré : `analyze.py` sur
> les WAV, lecture pin par pin des graphes, relevés sur l'instance PIE. Commit en attente (`R10`).
> 🖐️ **Un geste manuel reste dû** — cf. l'avant-dernière ligne.

- [x] **1 — `S_Jump` ×3 et `S_WallRide_Enter` ×2 resynthétisés** *(2026-08-23)*
      → Retours de Louis du J11 (`SPEC_AUDIO §2.1`, encadré « Retours de playtest »).
      → `S_Jump` : centroïde **2166 → 1167 Hz**, montée à −6 dB **0.4 → 11.7 ms**, crête
      **−3.4 → −8.5 dBFS**. **La cause du « sec » n'était pas l'enveloppe** : la rampe de 8 ms
      existait déjà, c'est `trim` qui la mangeait (elle passe sous −60 dBFS de la crête).
      `trim_out=False` + attaque portée à 24 ms.
      → `S_WallRide_Enter` : centroïde **2714 → 1822 Hz** (`S_WallRide_Loop` est à **1965 Hz** :
      l'accroche vit désormais dans la bande de la boucle qu'elle annonce), crest **20 → 16.2 dB**.
      Deux couches neuves — `body` (le poids du corps) et surtout **`scuff`**, un frottement qui
      *monte* après l'impact, résonné sur **980 / 1520 Hz = les pics exacts de `S_WallRide_Loop`**.
      → **Champ `gain` ajouté au catalogue de synthèse** pour porter la colonne « dB » de
      `SPEC_AUDIO §2` tant qu'aucune `SCL_*` n'existe. `S_Jump` = `−8 − (−3)` = **−5 dB**.
      ⚠️ À remettre à 0 le jour où les Sound Classes arrivent (sinon double vérité, R3).
- [x] **2 — Les 4 boucles, dans `BPC_PlayerAudio`** *(2026-08-23)* — `SPEC_AUDIO §8.2b`, neuf.
      → 4 `AudioComponent` persistants créés au `BeginPlay` par **`CreateSound2D`** (pas `Spawn` :
      slide et wall ride doivent rester muets jusqu'à leur fondu), détruits sur `EventEndPlay`.
      → 11 fonctions neuves, **aucune écrite en DSL** : `Audio|Components|Audio|FadeIn` est un
      `type_id` **ambigu** et seul `create_node` sait passer `declaring_class` (`§5.138`).
      → **`BPC_MovementState`, `BPC_Slide` et `BPC_WallRide` : zéro modification.** Le slide et le
      wall ride démarrent leur boucle **depuis l'intérieur** de `PlaySlideStart` / `PlaySlideEnd` /
      `PlayWallRideEnter`, déjà branchées au J11 (4 → 5 nœuds chacune).
      → 💀 **Les 4 `SoundWave` de boucle étaient `bLooping = false`** : elles auraient joué 2 s puis
      se seraient tues, sans qu'aucun graphe ne le montre (`§5.140`). Posé à `true`, relu.
- [x] **3 — Le vent, calé sur la croisière RÉELLE : 1800 → 3000 uu/s** *(2026-08-23)*
      → Même arbitrage qu'au J14d pour les speed lines et le FOV. Un vent qui ne monterait qu'à
      partir de 2500 ne s'entendrait **jamais** en conduite normale (`12_PIEGES §6.24`).
      → 9 clés `Instance Editable` dans `07_TUNING §16`, formules incluses. La couche 3–6 kHz suit
      **`Wind01²`**, donc elle n'apparaît que dans le haut du registre (`SPEC_AUDIO §4.2`).
      → Alimenté par le dispatcher **existant** `OnSpeedChanged` — meilleur qu'un timer 20 Hz : zéro
      appel à vitesse stable, meilleure résolution quand elle change.
      → **Mesuré en PIE, deux points** : `Wind01 = 0` → `0.0500 / 0.0000` (attendu `0.0500 / 0.0000`) ;
      `Wind01 = 0.2857` → `0.3214 / 0.0490` (attendu `0.32143 / 0.04898`). Le second point valide
      **aussi le carré** de la couche haute — en linéaire elle aurait rendu `0.171`.
- [x] **4 — `S_Dash_Ready` : dispatcher `OnDashRecharged` sur `BPC_Dash`** *(2026-08-23)*
      → **`UpdateCharges` : 22 → 24 nœuds.** Aucune logique de charges, de cooldown ni de vélocité
      touchée ; **une seule** connexion existante re-routée (`FunctionEntry.then`).
      → ⚠️ Le `Branch` est **avant** les deux `Set`, et c'est structurel : sa condition vient d'une
      chaîne de nœuds **purs** lisant `DashCharges` et `ChargeTimer`. Placé après, il aurait relu les
      valeurs neuves, la condition aurait été toujours fausse, et le son ne serait **jamais** parti —
      `12_PIEGES §2.3b`, compilation verte.
      → Recomptage des **18** graphes de `BPC_Dash` : seul `UpdateCharges` a bougé.
      `BP_PlayerCharacter:EventGraph` 66 → 74, les 9 events d'input intacts (contrôle **sur les pins**).
- [x] **6 pièges neufs consignés** *(2026-08-23)* — `12_PIEGES §5.137` à `§5.142` : `set_properties`
      n'applique que **la première** propriété sur une instance PIE (prouvé par A/B en inversant
      l'ordre des clés) · les `type_id` en double sont des surcharges, `declaring_class` tranche ·
      aucun outil MCP n'importe ni ne réimporte, et l'auto-réimport ne se déclenche pas · un
      `SoundWave` naît `bLooping = false` · deux interpréteurs Python, un seul porte `numpy` · une
      sonde PIE dont le pawn est recréé entre l'armement et la mesure rend un `0` crédible et faux.
- [ ] 🖐️ **GESTE MANUEL DÛ — les 5 WAV ne sont PAS réimportés.** Aucun toolset ne sait le faire
      (`§5.139`) et l'auto-réimport ne s'est pas déclenché (mesuré : `duration` inchangée).
      **Content Browser → `Audio/SFX/Movement/` → sélectionner `S_Jump_01/02/03` et
      `S_WallRide_Enter_01/02` → clic droit → Reimport → sauvegarder.** Preuve que c'est fait :
      la `duration` des `SoundWave` doit passer de `0.115 / 0.107 / 0.127` à **`0.155 / 0.144 / 0.169`**
      et de `0.179 / 0.164` à **`0.220 / 0.202`**. **Tant que ce n'est pas fait, Louis entend encore
      les anciens échantillons** ; le reste du lot ne dépend pas de ce geste.
- [x] **Aucun échafaudage laissé.** Les sondes vivaient uniquement sur l'instance PIE
      (`speedBroadcastMinDelta`, seuils du vent), remises à `1.0` / `1800` / `3000` et **relues** ;
      PIE arrêtée. Le graphe scratch `ZZScratch`, créé pour sonder les pins sans polluer un graphe
      validé (`§2.12`), a été **supprimé** — `BPC_PlayerAudio` porte 21 graphes, aucun `ZZ*`.

### J14f — Le faisceau sort de l'additif, un seul magenta, et le dash laisse une traînée

> ⏳ **Non joué.** Tout est vérifié dans l'éditeur : compilation Niagara 0/0, log moteur relu après
> chaque écriture de matériau, diff avant/après de 390 champs sur `NS_LaserBeam`, recomptage des
> 18 graphes de `BPC_Dash`. **Aucune de ces preuves ne dit qu'un pixel s'affiche** (`R12`,
> `12_PIEGES §5.117`). Commit en attente du retour de Louis (`R10`).

- [x] **1 — `M_VFX_Beam` : `NS_LaserBeam` sort du ruban additif** *(2026-08-24)* — dette J14b n°1.
      → **`Content/OVERDRIVE/VFX/Materials/M_VFX_Beam`** : 24 expressions, `MD_Surface`,
      **`BLEND_Translucent`**, `MSM_Unlit`, `TwoSided`, `bUsedWithNiagaraRibbons`. Contour navy
      intégré, comme `M_VFX_Unlit` — mais sur un masque **linéaire en `V`** (traversée de la
      largeur du ruban), pas radial. Une instance : **`MI_VFX_Trail`**.
      → 💀 **`ParticleColor` et non `VertexColor`** : mesuré en lisant le graphe de
      `DefaultRIbbonMaterial` avant d'écrire le nôtre, plutôt qu'en recopiant `M_VFX_Unlit`.
      → **Vérification du log obligatoire (`§5.130`) avec sonde discriminante** : blend fautif posé
      exprès → **2 `LogMaterial: Warning`** ; `MD_Surface` + `BLEND_Translucent` → **0**. Sur
      l'ensemble de la session, ces deux warnings volontaires sont les **seuls** du log.
      → **Rien d'autre du système n'a bougé** : empreinte de **390 champs** avant/après, **5**
      diffèrent — le matériau du renderer, et les 3 canaux + la description de `User.BeamColor`.
      `Absolute Beam Start/End` (`true`), `Loop Duration` et `Lifetime` (0.35 s), `bLocalSpace`
      (`false`), `BeamWidth` (4 uu) et les 4 User Params relus **un par un** : intacts.
- [x] **2 — Un seul magenta joueur** *(2026-08-24)* — dette J14b n°2, arbitrage appliqué.
      → **`PALETTE.md §8` fait autorité** (`D3`) et R3 interdit deux vérités : la valeur retenue est
      **`(0.806952, 0.033105, 0.155926)`**, la conversion sRGB→linéaire. L'ancienne
      `(0.910, 0.200, 0.431)` était le HEX ÷ 255.
      → **Balayage complet des 260 assets de `/Game/OVERDRIVE`** (36 CDO lisibles, 8 portant au
      moins une `LinearColor`) : **exactement 2 Blueprints** portaient la mauvaise valeur —
      `BP_LaserWeapon.BeamColor` et `BP_TargetDummy.DebugHitSphereColor`. `WBP_Hitmarker` portait
      déjà la bonne. Aucune autre occurrence.
      → Écrit et relu sur **11 porteurs** : CDO de `BP_LaserWeapon` · son `…_CAT` sur
      `BP_PlayerCharacter` · CDO de `BP_TargetDummy` · les **7 dummies placés** dans
      `L_Sandbox_Movement` (tous à l'ancienne valeur, `§5.127` confirmé une fois de plus) ·
      `NS_LaserBeam.User.BeamColor`. Zéro instance de `BP_LaserWeapon` en niveau.
      → ⚠️ **Mesuré avant d'écrire** : `AddUserVariables` sur un nom **existant** écrase le défaut,
      il ne duplique pas — testé sur une **copie jetable** de `NS_LaserBeam`, pas sur l'asset validé.
      → **Conséquence voulue : le faisceau devient plus saturé.** C'est un changement d'image,
      Louis juge.
- [x] **3 — `NS_Dash_Trail`** *(2026-08-24)* — dernier P0 mouvement de `SPEC_VFX §2.4`.
      → **`VFX/Niagara/NS_Dash_Trail`** : 1 émetteur `Trail`, CPU, `Once`, ruban sur `MI_VFX_Trail`,
      `CurveTension = 0.5`. 5 User Params (`TrailColor`, `TrailWidth 40`, `TrailLife 0.20`,
      `TrailDuration 0.16 = Dash_Duration`, `TrailSpawnRate 120`). `07_TUNING §16`.
      → **Fondu sans courbe** : `Ribbon Width Scale` et `Scale Alpha` ← `OneMinusFloat(NormalizedAge)`.
      C'est la parade au fait qu'aucun outil n'écrit un `CurveFloat` (`§5.114`).
      → ⚠️ **`bLocalSpace = false`, à l'opposé de `§5.133`, et volontairement** : une traînée doit
      rester **derrière** le joueur. À `true`, tous les points s'écraseraient sur le composant et il
      n'y aurait plus de traînée. Le composant, lui, est bien attaché.
      → **`BPC_Dash.StartDash` : 41 → 46 nœuds**, chirurgie pure. **Une seule connexion neuve**, sur
      le pin `then` de `SpawnSystemAtLocation` (`NS_Dash`, J14b) qui était **libre** — carte d'exec
      relevée avant/après, identique à une arête près. **Aucune** logique de charges, de cooldown ou
      de vélocité touchée. Les **17 autres graphes recomptés à l'identique** (`assert`).
      → 2 clés `Instance Editable` catégorie `FX` : `DashTrailFX` et `DashTrailOffset (0,0,−40)`,
      écrites et relues sur le CDO **et** sur `Dash_GEN_VARIABLE` (`§5.127`). Zéro
      `BP_PlayerCharacter` placé en niveau.
      → **Point non spécifié, tranché ici** : d'où part la traînée. Décision + justification dans
      `SPEC_VFX §2.4` et `07_TUNING §16`.
- [x] **4 pièges neufs consignés** *(2026-08-24)* — `12_PIEGES §5.143` à `§5.146` :
      **`AddModule` n'est pas idempotent** (ma propre erreur : un script lecture+écriture relancé
      3 fois a triplé 3 modules, en silence total) · `GetSystemCompileState` expire à 120 s
      indéfiniment et une **sauvegarde** débloque · le pin imbriqué d'un dynamic input ne se devine
      pas (`OneMinusFloat.Float`, pas `.Value`) · nuance à `§5.130` : `recompile` alerte parfois,
      donc ne jamais s'y fier. Plus une **exception ajoutée à `§5.133`** : local space pour un flash
      accroché, world space pour une traînée.
- [ ] ⚠️ **Observation non expliquée, sans effet mesuré** : `NS_Dash_Trail` garde
      `/Niagara/DefaultAssets/DefaultRIbbonMaterial` dans ses **dépendances de package**, alors que
      son unique renderer pointe bien sur `MI_VFX_Trail` (relu). `NS_LaserBeam`, lui, a perdu cette
      dépendance. Résidu du template `LocationBasedRibbon` ; re-poser le matériau puis re-sauver ne
      la retire pas. **Ce qui rend est `RendererProperties.Material`** — donc aucun impact attendu,
      mais c'est écrit pour que personne ne le redécouvre comme un bug.

---

## SEMAINE 3 — VERTICAL SLICE

> **Objectif** : 1 niveau complet + boss + scoring + loot, jouable du début à la fin.

### J15 — Blockout Level 01
- [x] Kit modulaire minimal (`SM_Module_*`, `Docs/Specs/SPEC_LEVELDESIGN.md §3`)
      → **2026-08-24 : 23/23 dans le moteur.** Dimensions, pivots, tris, `UCX`, Nanite off et
        preset `OD_LevelGeo` relus asset par asset. Journaux :
        `2026-08-24_Modules_Structure.md` (modélisation) + `2026-08-24_J15_Import_Et_Materiaux.md`
      → **bonus, avancé du J22** : `M_Env_Base`, `M_Env_Emissive` et 13 `MI_Env_*` créés et
        assignés aux 63 meshes d'environnement — **la dette « aucun `MI_` n'existe » du lot 1 est
        soldée**. Restent au J22 : `PP_ToonPost`, `M_Sign`, `M_Hologram`, `M_Player`.
      → **bonus, dette de semaine 1 soldée** : `BP_LightingRig` créé (`Art/Lighting/`, 4 composants,
        29 nœuds), avec `PDA_WorldData` et ses **4 `DA_World_*`**. `MPC_Global` a enfin ses écrivains
        pour `SunColor` / `SunDirection` / `AmbientColor` / `FogColor` / `WorldTint`.
        Journal : `2026-08-24_J15_LightingRig.md`
      → **écart E tranché** : les 40 props restent dans `Props/`, aucun `move`. Raison dans
        `SPEC_LEVELDESIGN §3.1`
      → ⚠️ **rien n'est validé visuellement** : intensités d'émissif (écart A) **et** rendu du rig,
        qui n'a jamais tourné faute d'être posé dans un niveau. Deux checklists en fin de journaux.
        **Le premier `stat GPU` de référence du projet reste à prendre**
- [x] Blockout complet de `L_W1_01_Ignition` *(2026-08-24, cf. `Docs/Journal/2026-08-24_J15_Blockout_W1_01.md`)*

      > ⏳ **Non joué.** 51 sondes de trace physique et un balayage de 661 points disent que la
      > géométrie est celle du plan et qu'elle est continue. **Aucune ne dit que c'est amusant**
      > (`R8`). Commit en attente du retour de Louis (`R10`).

      → **Plan de masse d'abord, sur demande de Louis** : `Docs/Specs/BLOCKOUT_W1_01.md`, trois
        versions. v1 ligne droite de 59 400 uu → *« c'est vraiment une ligne droite, il n'y a pas
        de virage »* → v2 repliée en Z de 129 050 uu → *« moins de slopes, plus de dénivelé positif
        qu'on monte avec des wall jump »* → **v3 construite**.
      → **`Content/OVERDRIVE/Levels/W1/L_W1_01_Ignition` — 441 acteurs, 25 dossiers d'outliner**,
        17 sections + 2 pads, **132 250 uu développés**, empreinte `84 000 × 34 800`, ~98 s de run
        propre. Généré par `Saved/j15_blockout.py`, qui fait autorité sur les cotes.
      → **Non-linéarité** : 3 virages à **90° placés dans les arènes de combat** — `D26` fait tourner
        le vecteur vitesse à 720 °/s **en conservant sa norme**, donc un 90° coûte 0.125 s à qui slide
        et beaucoup plus à qui ne le fait pas. Le virage devient l'endroit où la mécanique dominante
        du L1 paye. Plus 2 décrochages à 45°.
      → **+1 800 uu de dénivelé positif, entièrement au wall jump** : 2 puits de murs opposés à
        l'écartement de référence **1 000 uu** (`07_TUNING §17`), 3 sauts (+800) et 4 sauts (+1 000).
        Chacun a un escalier de secours, donc jamais bloquant.
      → **Pentes divisées par 4** : 2 zones de rampe (intro + final run) au lieu de 8 ; ailleurs des
        **décrochés secs de 400 uu**, qui ne coûtent aucune vitesse **et** arment le `MOVE_Falling`
        exigé par `§4.4` pour accrocher un mur.
      → 7 gaps (600 → 1 200, aucun obligatoire au-dessus de 1 200) · 3 raccourcis · 16 Grunts ·
        `BP_LightingRig` posé · `KillZ = −3 000`.
      → **2 corrections de doc imposées par la mesure** : `h_walljump` valait **136 uu** dans
        `SPEC_LEVELDESIGN §2.1/§2.4`, calculé sur l'ancien `WallJump_ZVelocity = 800` — la vraie
        valeur est **306** depuis `D48` (J6). Et `Block_200` était décrit « sautable » alors que
        200 uu > `h_saut` = 172.
      → **3 pièges consignés** (`12_PIEGES §5.149`–`§5.151`), dont **le mien** : un paveur de sol qui
        alignait son dernier module à droite **rebouchait le gap d'à côté** quand le tronçon faisait
        moins de 1 600 uu. Zéro erreur, zéro warning, 2 gaps sur 7 supprimés — trouvés **uniquement**
        par les traces.
      → ⚠️ **Écarts assumés, validés par Louis** : wall ride et verticalité passent en **L1** (`§7`
        les donnait en L3/L4, ligne mise à jour) · Speed Spaces sans rampe descendante (`§4.1`) ·
        16 Grunts et 3 raccourcis au lieu de 12 et 2 (`§7`) · 2 checkpoints (`§9.2`).
- [x] **🎮 JOUÉ par Louis le 2026-08-24 — le squelette est validé** : *« c'est vraiment cool […]
      sinon le flow du niveau est sympa »*. **Aucun reproche sur la structure** : ni les 3 virages
      à 90°, ni les 132 250 uu, ni le profil d'altitude. Les 4 reproches portent sur des choix de
      conception, tous consignés avec correctifs chiffrés dans `BLOCKOUT_W1_01 §10`.
- [x] **Chrono de debug temporaire** *(demandé par Louis)* — `Dev/BP_Debug_LevelTimer`, acteur sans
      composant, 58 nœuds. Départ `X = 1 000`, arrivée `X > 79 000 ET Y < 11 200`, remise à zéro au
      retour derrière le départ (indispensable : le restart `R` **ne recharge pas le niveau**, `§9.4`).
      Affichage par `PrintString` à `Key` constant — une ligne stable en haut à gauche, **sans UMG**.
      **Vérifié en PIE, 4 mesures discriminantes** : 0 avant la ligne · démarre et accumule ·
      s'arrête et **reste figé** · se remet à zéro. À retirer au J18 quand `BPC_ScoreManager` arrive.
- [-] **Les 4 correctifs du playtest — APPLIQUÉS PUIS ANNULÉS le 2026-08-24 sur demande de Louis**

      > 🔴 **« T'as déconné, reviens à la version de la map juste avant tes modifs, là y'a plus rien
      > qui va. »** Le niveau est revenu à son état d'avant l'itération : **442 acteurs, 16 Grunts,
      > les 25 dossiers d'origine**, et les 5 meshes ont retrouvé leur slot `MI_Env_Traversable`.
      > Vérifié : **51/51 sondes de cote**, meshes `git` propres, matériaux relus un par un.
      >
      > **La leçon est sur la méthode, pas sur le contenu** : j'ai enchaîné **quatre** changements
      > structurels — dont deux qui touchent la géométrie jouable et un qui modifie des **assets
      > partagés avec le sandbox** — **sans faire tester le premier**. `R4` et `R10` disent
      > exactement l'inverse : *prototype → test en jeu → c'est fun ?*. Un playtest après `C1` seul
      > aurait coûté 5 minutes et évité de tout défaire.
      >
      > Le contenu des 4 propositions reste valable et documenté (`BLOCKOUT_W1_01 §10` pour
      > l'analyse, `§12` pour ce qui avait été construit). **À reprendre un par un, avec un test
      > entre chaque**, quand Louis le décidera.

      *Ce qui avait été construit (conservé pour référence) :*

      1. **C1 — boucle de reprise** ✅ Les **20 marches** d'escalier des 2 puits sont supprimées.
         À la place : une `Ramp_800x400` de retour au pied de chaque puits (remonte les 400 uu
         jusqu'au palier d'entrée) et un **mur de fond** qui empêche de tomber dans le vide au
         bout. **La fosse permettait déjà de retenter** — on court, on saute, `BPC_WallRide`
         retrace dès qu'on est en `MOVE_Falling` ; il ne manquait que de quoi revenir.
         Rater coûte désormais **une reprise, pas 15 s de marches**.
      2. **D1 — les 2 *High Lines* dégagent** ✅ Remplacées par :
         → **2 voies de wall ride** (S5, S7) dont **le gap existant sert de tremplin** : il arme
           déjà `MOVE_Falling`, donc la voie est gratuite. **Le wall ride s'apprend à 28 s**,
           bien avant la première ascension à 50 s.
         → **2 cordes de wall cut à 45°** dans les arènes 2 et 3, lancées depuis le plateau de
           2 marches. **L'arène 1 n'en reçoit pas** : entrée et sortie y sont sur des faces
           adjacentes proches, la corde ne ferait gagner que **275 uu** — mesuré, pas supposé.
      3. **A2 + A1 — le rouge ne veut plus dire qu'une chose** ✅ **Mesure avant d'écrire** : le
         coupable n'était pas les props (ce niveau n'en utilise **aucun**) mais les **modules** —
         `MI_Env_Traversable` était porté par **toutes** les `Platform_800` et **toutes** les
         rampes, soit une centaine d'acteurs. Le mur de wall ride ne se distinguait que par une
         intensité 8 contre 2, sur une bande de 40 uu.
         → `Platform_800/400` et les rampes repassent en **blanc de structure** ;
         → `TraversalStrip_400` passe en `MI_Env_WallRide` et devient le **marqueur** ;
         → **56 liserés posés DEBOUT** (`pitch −90`, 1 600 uu de haut) sur les 8 surfaces de wall
           ride. Le vertical n'est pas cosmétique : **`D47` verrouille l'altitude d'accroche**,
           donc dans un puits on parcourt **toutes** les cotes — une bande à une hauteur ne peut
           pas marquer un mur qu'on traverse sur 1 200 uu de haut.
      4. **B1 + B3 — ennemis** ✅ **16 → 22**, dont **6 par arène** (plafond de `§4.2`) et
         **2 par arène posés sur la réception d'entrée**. Aucune statistique touchée : le Grunt
         frappe au contact à 125 uu, à 2 000 uu/s on est parti avant qu'il n'arme — le levier est
         de lui donner **l'occasion de toucher**, pas de taper plus fort (Test 5 : c'est la perte
         de vitesse qui fait mal, pas les PV).
      → **1 défaut trouvé par la mesure** : un `Pillar_400` de couverture **traversait le nouveau
        tremplin** de l'arène 2. Déplacé. Plus un garde-corps manquant au bout de la voie S5.
- [ ] **⏳ Arbitrage en attente — `B2`** : 2–3 `BP_Enemy_Shooter` latéraux et surélevés dans les
      Speed Spaces. C'est **le seul archétype qui menace un joueur rapide** (il vise là où on va,
      `§8.3`) et c'est lui qui a fait passer le Test 3 au J13. Écart à `§7`, qui donne L1 = Grunts
      uniquement — même nature que l'écart wall ride déjà accepté.
- [x] **`BP_LevelManager` posé** *(2026-08-24)* — **c'était la cause des ennemis inertes.**

      > 🔴 *« Les monstres ne se déplacent plus, les Grunts ne cherchent pas à nous tuer. »*
      > **Ils n'ont JAMAIS bougé.** `BP_LevelManager` est le seul à appeler
      > `BP_EnemyBase.SetEngaged(true)` : sans lui les 16 Grunts restaient `Dormant`. Il avait été
      > posé **à la main dans le sandbox** au J12 et je l'avais reporté « après le premier run » —
      > ce report est ce qui a cassé le combat.
      >
      > **Diagnostic mené par mesure, avec une hypothèse fausse écartée en route** : j'ai d'abord
      > soupçonné le NavMesh (le sandbox a 3 `NavMeshBoundsVolume`, ce niveau zéro). **Faux** —
      > `D71` fait chasser le Grunt en **ligne droite** par `AddMovementInput`, le NavMesh n'est
      > utilisé par personne. Un `grep -c BP_LevelManager` sur les deux `.umap` a tranché : 3 dans
      > le sandbox, **0 ici**.
      >
      > **Prouvé en PIE** : `engagedCount = 1`, `currentState = Attack`, **625,6 uu parcourus en
      > 2 s** vers le joueur.
      >
      > ⚠️ **Conséquence sur mon analyse du playtest** : le *« il va falloir buff les ennemis »* de
      > Louis n'était **pas** un problème d'équilibrage. Toute l'analyse `B1/B3/B4` de
      > `BLOCKOUT_W1_01 §10.2` traitait un **bug** comme un défaut de game design. À rejuger
      > maintenant que les Grunts fonctionnent.
      >
      > 📌 **`DetectionRange` du Grunt = 3 000 uu** (`07_TUNING §13`). À l'échelle de ce niveau et
      > à 2 000 uu/s, il se réveille quand le joueur est à **1,5 s** de lui, alors que `§8.1` exige
      > 6 000 uu de visibilité pour un ennemi qui attaque. **Premier curseur à rejuger.**
- [x] **`BP_LevelEndTrigger` + `BP_Checkpoint`** *(2026-08-24)* — `Systems/Level/`, 36 et 38 nœuds.
      Même patron que `BP_Debug_LevelTimer` : **aucun composant**, test de boîte à l'arithmétique
      dans le Tick — le patron déjà prouvé en PIE. Demi-taille `Instance Editable`, donc les cotes
      de `§9.2`/`§9.3` sont des **données**, pas du code (R3) :
      `LevelEndTrigger 3200 × 1600 × 1200` · `Checkpoint 2400 × 3200 × 800`.
      → **Posés** : fin à `(81 600, 10 400)`, CP1 à `(30 000, 4 800)` (entrée S5, avant le 1ᵉʳ
        cluster de gaps), CP2 à `(49 200, 33 200)` (entrée S12). Les `Arch_1600` repères leur
        servent de portail visuel.
      → **Vérifié en PIE** : les 3 passent `triggered` à `true` au franchissement, une seule fois,
        et le checkpoint mémorise `respawnLocation` (`30 000, 4 800, −300` puis `49 200, 33 200, −300`).
      → ⚠️ **Ce qui n'est PAS branché, et pourquoi.** `05_ARCHITECTURE §4` fait du LevelEndTrigger
        le déclencheur de `ComputeScore → WBP_Results → WBP_LootChest` : **aucun des trois n'existe**
        (J18/J19/J20). Et un checkpoint sert à respawn : **il n'y a aucune chaîne de respawn**.
        Construire la chaîne complète aujourd'hui produirait exactement le piège `§6.24` — du code
        que personne n'appelle. Les deux livrent donc **leur part observable** (le franchissement est
        vu et entendu, `§9.2` l'exige) **+ un dispatcher** prêt à être consommé au J18/J19.

> **🚦 J15 TERMINÉ.** `L_W1_01_Ignition` : **446 acteurs** — 417 modules · 16 Grunts ·
> `BP_LightingRig` · `BP_LevelManager` · 2 `BP_Checkpoint` · `BP_LevelEndTrigger` ·
> `BP_Debug_LevelTimer` · 7 acteurs moteur. Audit de transforms **417/417**, sondes de cote **51/51**.
> **Non joué depuis les correctifs** — commit en attente du retour de Louis (`R10`).

### J16 — Espaces de vitesse  ✅ **livré par le blockout du J15**
- [x] Sections de vitesse + corridors de wall ride
      → **5 Speed Spaces** : S4 (9 600) · S8 (7 200) · S11 (11 200) · S14 (12 400) · S16 (9 600),
        tous en 3 200 de large (cible `§4.1` : 2 400–4 000), sol continu, 3 `Pillar_200` chacun.
      → **2 corridors de wall ride** : les puits d'ascension S9 (6 400) et S13 (9 600), écartement
        **1 000 uu** *mesuré* (`07_TUNING §17`, valeur de référence), murs de 1 600 de haut,
        précédés d'un **décroché de 400** — le « déclencheur d'envol » qu'exige `§4.4`.
- [x] Une bifurcation Safe Way / Speed Way
      → **3** : raccourci A (S5), B (S7), C (S14, gap de 1 600 au dash). `§7` en demandait 2.
- [x] **Test** : traverser le niveau sans tirer est déjà agréable — **✅ VALIDÉ par Louis le 2026-08-24**,
      manche en main : « c'est vraiment cool […] le flow du niveau est sympa », 90 s chrono, 0 dégât reçu.

> **Le J16 n'avait plus de contenu à construire** : ses deux livrables étaient déjà dans le blockout
> du J15, et **mesurés**. Seul le playtest restait ; il est passé.

> ### 🔀 PERMUTATION DE NIVEAUX — 2026-08-24 (J17)
> Le même playtest a fait dire à Louis : *« comme c'est le premier niveau je pense qu'il faut qu'il
> agisse comme un tutoriel […] on garde ce niveau pour le 2ᵉ »*.
> **`SPEC_LEVELDESIGN §7` le disait déjà** — le L1 s'y intitule *« Intro mouvement »*, 90–110 s,
> 12 ennemis, 5 beats ; le J15 avait livré **2,23× ce brief**. Ce n'est donc pas un changement de
> scope mais un **retour au brief**, et le compte de 6 niveaux (`03_SCOPE_LOCK §1`) ne bouge pas.
>
> | Nom | Contenu depuis le 2026-08-24 |
> |---|---|
> | `L_W1_01_Ignition` | **le tutoriel** du J17, 178 acteurs |
> | `L_W1_02_Redline` | **le niveau du J15**, 447 acteurs, copie conforme vérifiée |
>
> Tout ce que la roadmap J15/J16 décrit ci-dessus concerne désormais **`L_W1_02_Redline`**.

### J17 — ~~Sections de combat~~ → **Tutoriel `L_W1_01_Ignition`** *(2026-08-24, cf. `Docs/Journal/2026-08-24_J17_Tutoriel.md`)*

> **Le J17 a changé de contenu sur retour de playtest**, pas par dérive. Voir l'encadré
> « permutation de niveaux » du J16. Ce qui était prévu ci-dessous reste vrai mais se rapporte
> désormais à `L_W1_02_Redline`, et le Tank glisse au J18.

- [x] **`L_W1_01_Ignition` reconstruit en tutoriel** — 7 sections, ~45 000 uu, **178 acteurs**,
      cible 50–65 s. Plan : `Docs/Specs/BLOCKOUT_W1_01_TUTORIAL.md`.
      Générateur déterministe `Saved/j17_tutorial.py` (leçon `12_PIEGES §5.157`).
      → **Chaque leçon est une forme dont il n'existe qu'une solution**, à `Speed_SprintCap` = 1500 :
        T1 gap **600** (portée 803, on passe en marchant — la 1ʳᵉ leçon ne punit pas) ·
        T2 **`Gate_Slide`**, ouverture **140 uu mesurée** (rien d'autre ne passe) ·
        T3 gap **1600** au wall ride (il faudrait 3000 uu/s au saut) ·
        T4 gap **1200** au dash (saut 803 → échec ; saut + dash 1703 → réussite, marge 503) ·
        T5 arène 3200² 4 Grunts + virage 90° · T6 récap + bifurcation Safe/Speed (`10_DoD §5`).
      → **D75 — pas de barrière d'arène.** Louis proposait de bloquer la sortie tant que les ennemis
        vivent ; `SPEC_LEVELDESIGN §1 P3` l'interdit nommément (*« rien n'arrête le joueur »*) et `§7`
        liste `arène fermée par un trigger` en Interdit. Le symptôme (*« on traverse trop facilement
        les arènes »*) vient de ce que **ne pas tuer ne coûte rien** — c'est le rôle du **score, J18**.
        **On rejuge manche en main une fois le score branché.**
      → **D76 — le tutoriel enseigne par la géométrie, pas par un verrou de mécaniques.** La séquence
        demandée force déjà chaque mécanique dans l'ordre ; un verrou aurait touché `BPC_Slide`,
        `BPC_Dash` et `BPC_WallRide` (5, 6 et 2 refontes, tous validés manche en main) sans rien
        ajouter. `§9.1` dit déjà « aucun tutoriel bloquant ».
      → **D77 — les fosses de rattrapage deviennent des tranchées de 150 uu** (< `h_saut` = 172).
        On en ressort toujours au saut, donc **aucun acteur n'est posé dans la trajectoire** — c'est
        ce qui supprime le bug `12_PIEGES §5.159` au lieu de le réparer. Compromis assumé : en T3/T4
        la tranchée se traverse à pied, les leçons sont **fortement suggérées, pas forcées**.
      → **`WallRide_DetectDistance` = 70 uu a sauvé la section T3** : le plan posait **un seul mur**
        à 800 uu de l'axe, il n'aurait jamais été détecté. Remplacé par **deux murs opposés à 1000 uu**,
        le seul écartement validé au playtest (J6, `07_TUNING §17`). **Mesuré : 1000.0 exact.**
      → **Mesures** : 27/27 sondes de cote (9 écarts au 1ᵉʳ passage, tous corrigés) · balayages de
        continuité X et Y au pas de 200 → **0 gap rebouché, 0 trou** · 3 pièges neufs
        (`12_PIEGES §5.158`–`§5.160`).
- [ ] **Test** : le tutoriel apprend le jeu sans jamais bloquer — **pour Louis** (`R8`)
- [x] **`BP_Enemy_Tank` + `DA_Enemy_Tank`** *(2026-08-24, demandé par Louis pour clore le J17)*
      → **Le Tank est à 90 % un DataAsset.** Architecture constatée en lisant `BP_EnemyBase` :
        `UpdateAI` est une **FSM générique** (`Advance → Windup → Attack → Recover`) entièrement
        pilotée par le DataAsset, `FireAttack` ne branche que sur `bAttackIsProjectile`, et
        `BP_Enemy_Grunt`/`_Shooter` ne contiennent **aucune logique propre** — 5 overrides hérités
        et un `EnemyData`. Les deux assets sont donc **dupliqués du Grunt** (même famille
        corps-à-corps) puis retunés. Script : `Saved/j17_tank.py`.
      → 📌 **Le `Slam` existait déjà sans qu'on le sache.** `TickAttack` en corps-à-corps fait un
        `SphereTrace` de rayon `CapsuleRadius + 55` **centré sur l'ennemi** : à `CapsuleRadius = 95`
        le Tank frappe dans un rayon de **150 uu**. C'est l'AoE de `SPEC_ENEMIES §6`, gratuite.
      → **30/30 clés relues conformes** après écriture. Silhouette appliquée par le Construction
        Script et **vérifiée sur l'acteur posé** : capsule `259 / 95`, mesh `SK_Enemy_Tank` à
        l'échelle **1.44** avec offset `−259`, hitbox tête rayon 86 à `Z 316`.
      → **Vérifié en PIE** : `MaxHealth 400`, `MaxWalkSpeed 150`, état `Dormant` hors des 3500 uu de
        détection. Un `TEST_Tank` est posé dans `L_Sandbox_Movement` à `(0, 2500, 300)`.
      → 📌 **`ArchetypeIndex` n'est PAS une clé morte — correction de ma propre analyse.**
        Je l'avais annoncée morte après avoir balayé les 20 graphes de `BP_EnemyBase`. Elle est lue
        par **`ABP_Enemy`**, pas par la base : `AnimState = f(EnemyState) + 3 × ArchetypeIndex`,
        ce qui donne Grunt `1/2/3`, Shooter `4/5/6`, **Tank `7/8/9`**. `ArchetypeIndex = 2` était
        donc indispensable, pas décoratif. **Leçon : « aucune fonction ne la lit » exige de
        balayer TOUS les Blueprints, pas seulement celui qu'on regarde.**
      → ⚠️ **`SPEC_ENEMIES §6` annonce un `StateTree ST_Enemy_Tank`. Il n'existe pas et n'est pas
        nécessaire** : la FSM de `BP_EnemyBase` fait le travail. La spec est à corriger.
- [x] **Dette du Tank — les trois points sont implémentés ET VALIDÉS par Louis** *(2026-08-24)*
      → ✅ **Le point faible dorsal existe.** 📌 **Il était bien plus simple que la spec ne le dit.**
        `SPEC_ENEMIES §2` décrit un `ApplyDamage` qui lirait `HitBone` et appliquerait un
        multiplicateur : **c'est faux, ce n'est pas l'implémentation réelle.** `ApplyDamage`
        n'applique aucun multiplicateur et ne lit jamais `HitBone` ; le calcul est **côté arme**,
        et `BP_LaserWeapon.IsHeadshot` vaut exactement
        `ComponentHasTag(Hit.HitComponent, "Head")`. **Un composant taggé `"Head"` vaut donc le
        multiplicateur, point.** Ni `ApplyDamage`, ni `BP_LaserWeapon`, ni aucun DataAsset n'ont
        été touchés — et le piège `§5.161` est contourné par construction.
      → Nouvelle fonction **`ApplyWeakPointHitbox`** appelée en fin d'`ApplyEnemyVisuals`, donc
        exécutée **au Construction Script** : le composant est **visible dans le viewport**, ce qui
        rend enfin possible la vérification d'œil du socket dorsal réclamée par `07_TUNING §13`.
        `AddComponentByClass(SphereComponent)` → attache au socket **`back`** du Mesh → tags
        **`["Head","WeakPoint"]`** (le second ne sert pas encore : il est là pour brancher le
        *stagger sur point faible* sans re-toucher à la collision) → `QueryOnly`, ignore tout,
        **Block sur `ECC_GameTraceChannel3`**, la recette exacte de la `HeadHitbox`.
      → **Conditionné à `ArchetypeIndex == 2`** : Grunt et Shooter ne gagnent ni composant ni coût.
      → ⚠️ **Le piège d'échelle est traité** : le Tank est le seul ennemi à `MeshScale = 1.44`, et
        un composant attaché au Mesh en hérite — un rayon de 70 aurait valu **101 uu** en monde.
        Neutralisé par `SetWorldScale3D(1,1,1)` **avant** `SetSphereRadius`. **Non mesuré en jeu.**
      → Rayon dans **`WeakPointRadius`** (float, `Instance Editable`, Category `Silhouette`,
        défaut **70** `[À CALIBRER]`), sur le Blueprint et non dans le `PDA` — parade prescrite
        par `12_PIEGES §5.161`, autorisée par `R3`. Plus petit que la `HeadHitbox` du Tank (86)
        pour que contourner reste un effort.
      → ⚠️ **Arbitrage ouvert, à trancher manette en main** : la tête du Tank vaut **aussi** ×3
        (`07_TUNING §13`). Le point faible ne *force* donc pas encore le contournement — il
        l'autorise. Si on veut le forcer, il faut un « casque » (retirer le tag `Head` de la
        `HeadHitbox` du Tank). La doc ne tranche pas ; je n'ai pas inventé.
      → ✅ **Les animations d'attaque sont branchées** *(2026-08-24)*. J'avais annoncé l'AnimGraph
        non éditable par outil, **sur la seule base que `read_graph_dsl` le rend vide — c'était faux** :
        `find_nodes`, `get_node_infos`, `create_node` et `connect_pins` y fonctionnent tous.
        L'AnimGraph n'est pas une state machine mais une **cascade de `Blend Poses by bool`**
        (`BlendPose_0` = clip, `BlendPose_1` = suite de chaîne). 3 étages insérés entre le dernier
        maillon et `Output Pose` : `A_Tank_SlamWindup` (==7) · `A_Tank_Slam` (==8) ·
        `A_Tank_Stagger` (==9), blend 0.1. Script `Saved/j17_abp_tank.py`.
        **Vérifié** : 3/3 clips en dépendance de `ABP_Enemy`, chaîne relue de bout en bout, zéro
        orphelin, Grunt et Shooter intacts. **Cycle observé en PIE** :
        `Engaged → Windup → Attack → Recover → Engaged → Windup → Attack`.
      → ⚠️ **Reste la marche** : `A_Tank_Walk` n'est pas branché (le fond de cascade est le blend
        `Idle/Run` partagé). Cf. `§13` — sa marche vaut **136 uu/s** contre `MoveSpeed 150`.
      → **`AttackRange` 350 contre une AoE de 150.** Il arme son slam à 350 uu et ne touche qu'à
        150 : il frappera souvent dans le vide. C'est peut-être voulu (on esquive en reculant),
        mais **ça se tranche manette en main**, pas sur le papier.
- [x] **Test** : le Tank est un péage, pas un mur — **validé manette en main par Louis** *(2026-08-24)*
      → Trois allers-retours de calibrage : épicentre déporté à 250 uu devant, dégâts 30 → 80,
        projection radiale activée, zone 400 → 550 → **950 uu**, `AttackRange` 150 → **700**.
- [ ] Calibration des Grunts de `L_W1_02_Redline` — **repoussée après le score (J18)**, pour la
      raison de `D75` : on ne tune pas un placement dont le coût n'est pas encore mesurable.

<details><summary>État du J17 tel qu'il était planifié avant la permutation (2026-08-24)</summary>

- [ ] `BP_Enemy_Tank` + `DA_Enemy_Tank` — **rien n'existe côté Blueprint.** Recensé dans le projet :
      `SK_Enemy_Tank`, `PHYS_Enemy_Tank`, 5 animations (`A_Tank_Idle/Walk/Slam/SlamWindup/Stagger`)
      et 4 sons de pas. **Ni `BP_Enemy_Tank`, ni `DA_Enemy_Tank`.** C'est un **archétype d'ennemi
      complet** à construire, pas un réglage.
      → 📌 **Et il n'a rien à faire dans `L_W1_01`** : `SPEC_LEVELDESIGN §7` donne **L1 = Grunts
        uniquement**, le Tank apparaît en **L3** (`L_W1_03_Crossfire`, « + 2 Tanks »). Ce point du
        J17 est donc du travail **pour un autre niveau**.
- [~] Placement des ennemis du niveau 01 — **16 Grunts posés**, mais **jamais calibrés**.
      → ⚠️ Le retour de Louis *« il va falloir buff les ennemis »* portait sur des ennemis
        **inertes** (`BP_LevelManager` manquant, corrigé le 2026-08-24). **Toute la calibration est
        à refaire depuis zéro**, maintenant qu'ils bougent.
      → ✅ **`DetectionRange` Grunt `3 000 → 6 000`** *(2026-08-24, demandé par Louis)*.
        `§5.1` dimensionne les niveaux 1–3 pour **3 000 uu/s** et `§8.1` exige à cette vitesse
        **6 000 uu** pour un ennemi **qui attaque** ; à 3 000 le Grunt se réveillait quand le joueur
        était à **1,5 s** de lui — une embuscade, pas un combat.
        **Mesuré en PIE** : `engagedCount` = **0 à 6 500 uu · 1 à 5 500 · 3 à 3 000** (borne
        extérieure testée en premier, l'hystérésis de 400 uu du manager fausserait l'ordre inverse).
        Aucun coût CPU : `EnemyMaxEngagedSimultaneous = 8` plafonne toujours.
      → 📌 Deux **corrections de doc** relevées au passage : `MoveSpeed` `550 → 700` et
        `AttackRange` `200 → 700`. L'asset portait déjà ces valeurs depuis le J13, `07_TUNING §13`
        ne les avait jamais suivies.
      → **Reste à calibrer manette en main** : le nombre par arène, leur placement, et le reste des
        statistiques. Rien de tout ça n'a de sens avant un playtest.
- [ ] **Test** : il vaut mieux tuer en mouvement qu'à l'arrêt (Test 3) — **pour Louis** (`R8`)

</details>

### J18 — Scoring
- [ ] `BPC_ScoreManager` : temps, kills, vitesse, `S_LevelScore`
- [ ] `BPC_StyleMeter` + `DT_StyleEvents`
- [ ] Affichage temps réel du style
- [ ] **⏳ Dette J9 à solder — `Style_Loss_Heat` (`11_ARBITRAGES D58`)** : brancher le timer de
      `BPC_Heat` sur `BPC_StyleMeter` (`SPEC_SCORE_RANK §4.2b`). La perte est **déjà calculée et
      affichée** depuis le J9 (`BPC_Heat.GetCurrentStylePenalty()`, `SPEC_UI_HUD §3.3a`) : la valeur
      affichée **devient** la valeur appliquée, rien n'est à réécrire.
      ⚠️ **Ce n'est pas un `E_StyleEvent`** : perte **continue**, hors `DT_StyleEvents`, hors
      dégressivité et hors anti-farm. Vérifier aussi que `Style_Gain_HighSpeedSustain` et
      `Heat_CoolSpeedThreshold` portent bien **la même valeur de seuil** (`07_TUNING §11`/`§14`).
      → **Ce jour-là, rejouer la question laissée ouverte au J9** : *« est-ce que ça punit trop ? »*.
      Louis a validé la chaleur au J9 en disant explicitement qu'il **ne pouvait pas encore le
      savoir** — la jauge coûtait un nombre affiché, pas un score. Une fois `Style_Loss_Heat`
      branchée, **`−0.20 /s` est le premier curseur à rejuger**, avant `Heat_CoolPerHeadshot` (25)
      et `Heat_CoolRateAtSpeed` (20/s). Les trois se règlent ensemble ou pas du tout.
      → `BPC_Heat.StyleLossHeatPerSecond` (`Instance Editable`, défaut 0.20) **disparaît** au profit
      du DataAsset du style ; `GetCurrentStylePenalty()` reste la source unique et **ne change pas**.

### J19 — Rank, résultats & vies
- [ ] Calcul du rank, `S_RankThresholds`, `PDA_LevelData`
- [x] `WBP_Crosshair` — **fait en avance au J8** (demande de Louis). Widget autonome, prêt à être
      embarqué dans `WBP_HUD`. Affiché depuis `PC_Overdrive::BeginPlay` en attendant ; au J19 c'est
      `WBP_HUD` qui le portera → **retirer l'`AddToViewport` du PC à ce moment-là**
      (le handle est déjà stocké dans `PC_Overdrive.CrosshairWidget`).
      Cf. `SPEC_UI_HUD §3.1` + `Docs/Journal/2026-08-20_J8_Crosshair.md`.
- [ ] `WBP_HUD` complet + `WBP_LivesCounter`
- [ ] `WBP_Results` + comparaison S RANK vs YOUR RUN
- [ ] Système de vies : `Run_MaxLives`, `ConsumeLife()`, `WBP_RunFailed` (`11_ARBITRAGES D1/D31`)
- [ ] Calibration des seuils du niveau 01
- [ ] **Test** : on comprend en 2 s pourquoi on a eu A et pas S (Test 6)

### J20 — Loot & upgrades
- [ ] `PDA_UpgradeDefinition` + le catalogue d'upgrades
- [ ] `DT_LootTable_D` → `_S`
- [ ] `BP_LootChest` + algorithme de tirage
- [ ] `BPC_UpgradeManager` + `BPC_PlayerStats`
- [ ] `WBP_LootChest`
- [ ] **Test** : le loot donne envie de continuer (Test 7)

### J21 — Boss prototype
- [ ] `BP_BossBase` : phases, barre de vie, arène
- [ ] `BP_Boss_01` prototype jouable, 3 attaques
- [ ] `L_W1_Boss` blockout
- [ ] **🚦 GATE SEMAINE 3** — le jeu se joue du début à la fin

---

## SEMAINE 4 — PRODUCTION + POLISH

> **Objectif** : le contenu. À ce stade on ne crée plus de système, on remplit.
> **Toute nouvelle idée de système va au backlog. Sans exception.**

### J22 — Finalisation Level 01
- [ ] Passe de polish complète sur `L_W1_01`
- [ ] Toon shader + matériaux appliqués
      → **entamé en avance le 2026-08-20** : `M_Weapon_Base` + les 4 `MI_Weapon_*` de l'arme FP sont
      créés et assignés aux 4 slots de `SM_Weapon_LaserPistol`
      (`Docs/Journal/2026-08-20_Materiaux_Arme.md`, `SPEC_ART_DIRECTION §6.4`).
      Restent au J22 : `PP_ToonPost`, `M_Env_Base`, `M_Env_Emissive`, `M_Sign`, `MPC_Global`.
      ⚠️ Tension de palette (arme rouge / tir magenta) en attente d'arbitrage — `§6.4.1`.
- [ ] `L_W1_01` sert de **référence de qualité** pour tous les autres

### J23 — Level 02
- [ ] Blockout + ennemis + seuils de rank
- [ ] Thème : grandes sections de vitesse

### J24 — Level 03
- [ ] Blockout + ennemis + seuils de rank
- [ ] Thème : movement + combat combinés

### J25 — Boss 01
- [ ] Finalisation du Boss 01 : 2 phases, VFX, SFX, arène habillée

### J26 — Level 04
- [ ] Thème : movement avancé. World 2, nouvelle palette

### J27 — Level 05
- [ ] Thème : vitesse optimisée, raccourcis exigeants

### J28 — Level 06 + Boss 02
- [ ] `L_W2_06` gauntlet final
- [ ] `BP_Boss_02` prototype
- [ ] Menus : `WBP_MainMenu`, `WBP_Settings`, `WBP_Pause`
- [ ] Chaînage complet de la run, de bout en bout
- [ ] **🚦 GATE FINALE**

---

## POST-PRODUCTION (jours restants)

Par ordre de priorité (`Docs/10_DEFINITION_OF_DONE.md §4`) :

1. **Movement** — dernière passe de tuning
2. **Combat** — équilibrage TTK, heat, headshots
3. **Audio** — remplacer tous les placeholders, mix
4. **VFX** — passe P1/P2
5. **Camera** — shakes, transitions, confort
6. **Level design** — seuils de rank de tous les niveaux, raccourcis
7. **UI** — polish, animations, DPI
8. **Art secondaire** — props, éclairage, décor
9. **Optimisation** — profiling, 60 fps stable
10. **Bugs**

---

## Suivi hebdomadaire

| Semaine | Heures prévues | Heures réelles | Gate passée ? | Décision de scope |
|---|---|---|---|---|
| S1 | 20 h | J1→J7 bouclés en **2 jours calendaires** (2026-08-18 → 19) | ✅ **oui**, le 2026-08-19 | **Bunny hop retiré du scope (D52)** — le mouvement v1 compte 6 mécaniques, pas 7. Retrait *par le test*, pas par manque de temps |
| S2 | 20 h | J8 bouclé le 2026-08-20 (1 jour calendaire, 6 passes de correctifs sur retour manche en main) | — | **Le combat a forcé à retoucher le mouvement** : slide (`D53`), wall ride (`D54/55`), dash (`D57`). Aucune coupe de scope. Dette ouverte : l'aide à la visée ne pilote rien |
| S3 | 20 h | | | |
| S4 | 20 h | | | |

---

## Risques et parades

| Risque | Signal d'alerte | Parade |
|---|---|---|
| Movement trop compliqué | J7 pas atteint | Couper bunny hop, garder les 6 autres |
| Vitesse illisible | Impossible d'anticiper les obstacles | Baisser `Speed_HardCap`, élargir les espaces |
| Level design trop long | > 4 h pour un niveau | Réduire à 90 s, réutiliser des patterns |
| Trop de contenu | S4 J24 en retard | Passer au Repli 1 ou 2 (`Docs/03_SCOPE_LOCK.md §6`) |
| Loot trop complexe | Plus de 2 h sur l'algorithme | Retirer les modificateurs, garder les stats pures |
| Le joueur ignore les ennemis | Test 3 échoue | Augmenter le poids des kills dans le score |
| Le joueur s'arrête pour tirer | Test 7 échoue | Baisser le TTK, augmenter les gains de style en mouvement |
| **Perf : le rendu éclairé coûte trop cher** | < 60 fps sur un niveau chargé | Réduire `Dynamic Shadow Distance`, passer les meshes en `Static`, baisser la qualité Lumen. **Nouveau risque n°1 depuis la DA v2** |
| **Les 3 vies bloquent le joueur** | Il n'ose plus prendre la ligne rapide | Monter `Run_MaxLives` ou activer `Run_LivesRefillOnBoss` (`07_TUNING §18`) |
