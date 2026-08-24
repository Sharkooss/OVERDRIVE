# Journal — 2026-08-22 — Jour 14 (session « feedback d'encaissement »)

**Temps effectif** : ~2 h agent
**Objectif du jour (roadmap)** : J14 — premier passage de juice. Cette session ne couvre que le
**feedback visuel d'encaissement du joueur** : `CS_TakeDamage` + flash écran rouge.

---

## Fait

- **`CS_TakeDamage`** — `Content/OVERDRIVE/Player/Blueprints/Shakes/CS_TakeDamage.uasset`,
  Blueprint de parent **`LegacyCameraShake`** (`/Script/EngineCameras.LegacyCameraShake`, hiérarchie
  vérifiée par `search_subclasses` **avant** d'appeler la factory — mémoire
  `unreal-mcp-factory-modals`). Dossier `Shakes/` créé.
  Valeurs de `SPEC_CAMERA_JUICE §5` posées sur le CDO, **relues après `compile_blueprint`** et non
  juste après écriture (`12_PIEGES §5.25`).
- **`WBP_DamageFlash`** — `Content/OVERDRIVE/UI/HUD/WBP_DamageFlash.uasset` : `CanvasPanel FlashRoot`
  + `Image FlashOverlay` ancré plein écran (`Brush.DrawAs = RoundedBox`, rayons 0 — sans quoi UMG ne
  dessine **rien**, `12_PIEGES §5.43`). 6 variables, 2 fonctions, `PreConstruct` + `Tick`.
- **`PC_Overdrive`** — `SetupDamageFlash()` (création + `AddToViewport`) et `NotifyPlayerDamaged()`
  (IsValid + `ShowDamageFlash`), sur le modèle exact de `NotifyHitConfirmed`. **Un seul nœud** inséré
  dans l'`EventGraph` par chirurgie : 12 → 13.
- **`BP_PlayerCharacter`** — `PlayDamageFeedback()` (shake + notify), et **un seul nœud** inséré en
  fin de `TakeEnemyHit` : 7 → 8. Les trois appels du J13 (`ApplyHealthDamage`,
  `ApplySpeedPenaltyPercent`, `PlayHurt`) sont **intacts et dans l'ordre**.
- Les 4 Blueprints recompilés en **`warnings_as_errors`** et sauvegardés.

## Pas fait / reporté

- Les 4 autres `CS_*` (`LaserFire`, `Headshot`, `MeleeHit`, `HardCollision`), le camera tilt, le FOV
  dynamique. Hors périmètre de la session.
- L'anti-cumul inter-catégories et `ShakeScale` du `SG_Settings` : les deux supposent
  `BP_PlayerCameraManager` / `SG_Settings`, qui n'existent pas.

## Décisions prises

| Décision | Fichier de doc mis à jour |
|---|---|
| **Le flash de dégât est un widget UMG, pas un blendable de post-process.** Motif, contrat visuel tenu (alpha blend sur une couleur de luminance 0.134 → ça assombrit), coût et **condition de sortie** | `SPEC_CAMERA_JUICE §9` (encadré dédié) + `07_TUNING §16` |
| `DamageFlash_ZOrder = −10` : le flash passe **sous tout le HUD**, pour imiter un post-process (qui teinte la scène 3D, pas les widgets composés par-dessus) | `07_TUNING §16` |
| `oscillationBlendInTime = 0.0` — absent de la spec. Un dégât est subi : il frappe à pleine amplitude frame 0 | `07_TUNING §16` |
| Fréquences de **translation** du shake = celles de la rotation du même rang (X↔Pitch, Y↔Yaw, Z↔Roll) — absentes de la spec. Battre en phase, sinon c'est une bouillie | `07_TUNING §16` |
| `bSingleInstance = true` sur `CS_TakeDamage`, **en remplacement provisoire** de l'anti-cumul par `ActiveShake_Damage` que la spec confie à un Blueprint inexistant. À retirer quand il arrivera | `07_TUNING §16` + `SPEC_CAMERA_JUICE §5` |
| `fOVOscillation = 0` posé **explicitement** : le shake ne touche jamais au FOV (`§2.1`, un seul écrivain) | `07_TUNING §16` |
| **Contradiction de doc signalée** : l'en-tête de `SPEC_CAMERA_JUICE` dit que toutes les valeurs vivent dans `07_TUNING`, mais son `§5` porte son propre tableau chiffré. Arbitrage écrit, pas contourné | `07_TUNING §16` (encadré) |

## Valeurs ajoutées

> Aucune valeur existante modifiée. `Shake_TakeDamage` (0.8) était déjà au tuning et est utilisée telle quelle.

| Clé | Valeur | Où | Statut |
|---|---|---|---|
| `oscillationDuration` / `BlendOut` | 0.30 / 0.18 s | CDO `CS_TakeDamage` | À CALIBRER (de `SPEC §5`) |
| `oscillationBlendInTime` | **0.0 s** | CDO `CS_TakeDamage` | **À CALIBRER — neuf** |
| `locOscillation.{x,y,z}.frequency` | **12 / 10 / 8 Hz** | CDO `CS_TakeDamage` | **À CALIBRER — neuf** |
| `bSingleInstance` | **true** | CDO `CS_TakeDamage` | **À CALIBRER — neuf, provisoire** |
| `DamageFlashAlpha` | 0.25 | `WBP_DamageFlash` | À CALIBRER (de `SPEC §9`) |
| `DamageFlashHoldTime` | 0.08 s | `WBP_DamageFlash` | À CALIBRER (de `SPEC §9`) |
| `DamageFlashFadeTime` | 0.15 s | `WBP_DamageFlash` | À CALIBRER (de `SPEC §9`) |
| `DamageFlashColor` | `(0.577580, 0.012983, 0.027321, 1)` | `WBP_DamageFlash` | À CALIBRER — `OD_Red_Danger` **linéaire** |
| `DamageFlash_ZOrder` | **−10** | `PC_Overdrive` | **À CALIBRER — neuf** |
| `ShakeTakeDamage` | 0.8 | `BP_PlayerCharacter` | reprise de `Shake_TakeDamage` |

## Ce qui a été MESURÉ (et ce qui ne l'a pas été)

**Mesuré, en PIE, sur les objets du monde de jeu — pas sur les CDO :**

| Question | Mesure | Verdict |
|---|---|---|
| `SetupDamageFlash` s'exécute-t-il au `BeginPlay` ? | `PC.DamageFlashWidget = WBP_DamageFlash_C_0` (non nul) | ✅ |
| Les variables neuves naissent-elles à zéro (`§5.27`/`§5.34`) ? | `0.25 / 0.08 / 0.15 / rouge` sur l'**instance en jeu** | ✅ non |
| `ShakeTakeDamage` sur le pawn en jeu | `0.8` | ✅ |
| Le fondu s'exécute-t-il, et avec la bonne courbe ? | Flash **capté en vol** : `Elapsed = 0.125` → `RenderOpacity = 0.17499999`. Attendu `0.25 × (0.23 − 0.125)/0.15 = 0.175` | ✅ **au chiffre près** |
| Le flash se termine-t-il ? | Échantillon suivant : `Elapsed = 0.25` ≥ 0.23 → `bFlashActive = false`, `visibility = Collapsed` | ✅ |

**NON mesuré, et je ne prétends pas le contraire :**

- **Le camera shake ne joue peut-être pas.** Aucune propriété d'un `PlayerCameraManager` n'expose la
  liste des shakes actifs : ni `list_properties` ni PIE ne peuvent le prouver. Ce qui est vérifié,
  c'est l'**asset** (relu après recompilation) et le **graphe** (`self` et `Scale` connectés,
  `ShakeClass` littéral posé). **Ça ne prouve pas l'exécution.** Seul Louis peut trancher.
- **Aucun pixel n'a été regardé** (`12_PIEGES §5.43`). La couleur, l'opacité et la géométrie du voile
  sont validées en introspection ; leur **rendu** ne l'est pas.
- Ni l'intensité du shake, ni celle du flash n'ont de valeur « juste » vérifiable autrement qu'en jeu.

## Bugs rencontrés

| Bug | Gravité | Corrigé ? |
|---|---|---|
| `AddWidget` : `parentWidget` reçoit le retour entier → *« Widget can't have children »* (message trompeur) | 🟠 | oui — `12_PIEGES §5.111` |
| `create_node` sur `UserInterface|EventTick` : *« does not exist »* alors que l'event **existait déjà** | ⚪ | oui — `12_PIEGES §5.112` |
| Git Bash réécrit `/Game/…` en `C:/Program Files/Git/Game/…` dans les arguments de script | 🟠 | oui — `12_PIEGES §5.113` |
| `HideDamageFlash` laissait `RenderOpacity` à sa dernière valeur (voile figé à 17.5 % si un tiers ré-affiche le widget sans passer par `Show`) | ⚪ | oui — la fonction remet l'opacité à 0 avant de collapser |
| `EventConstruct` vide posé par la factory UMG (`§5.66`) | ⚪ | oui — supprimé, 31 → 30 nœuds |

**Piège évité, pas rencontré** : la lecture d'une variable *après* son `Set` dans le même corps
(`12_PIEGES §2.3b`). `WBP_Hitmarker` porte cette forme depuis le J10bis — son `Tick` compare un
`_elapsed` capté **avant** l'écriture, donc réévalué **après** par ré-inlining, et sa durée effective
en est faussée. `WBP_DamageFlash` ne relit `FlashElapsed` qu'**après** son `Set` : toutes les lectures
voient la même valeur. La mesure PIE ci-dessus le confirme (0.175 exactement, pas 0.116).

## Ressenti de playtest

- **Aucun. Rien n'a été joué manche en main.** R8 / R10 : la feature n'est pas finie tant que Louis
  ne l'a pas jouée. Checklist fournie dans le compte rendu de session.

## Demain

- Retour de Louis → calibrer `ShakeTakeDamage` et `DamageFlashAlpha`, puis commiter (R10).
- Suite du J14 : `BP_PlayerCameraManager` (FOV dynamique, tilt), les 4 `CS_*` restants,
  et la **migration du flash** dans `PP_Vignette` une fois le camera manager en place.

---

## Vérifications de fin de journée

- [x] Tous les BP recompilés en `warnings_as_errors`, zéro erreur
- [ ] **3 minutes de jeu réel** — à faire par Louis
- [x] Roadmap cochée
- [x] Tuning à jour
- [ ] **Commit** — volontairement pas fait (R10)
