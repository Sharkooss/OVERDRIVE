# Journal — 2026-08-22 — Jour 14 — FOV dynamique par la vitesse

**Objectif du jour (roadmap)** : `J14 — FOV dynamique + CF_FOVBySpeed`
**Arbitrage cadre** : `D73` (`Docs/11_ARBITRAGES.md`) — le camera manager devient propriétaire
**unique** du FOV ; le kick du dash migre ; **le roulis ne bouge pas**.

---

## Fait

- **`Content/OVERDRIVE/Player/Blueprints/BP_PlayerCameraManager`** — parent `PlayerCameraManager`.
  Override de `BlueprintUpdateCamera`, **seul Tick caméra du projet** :

  ```
  BlueprintUpdateCamera(CameraTarget)          6 nœuds
    |- ResolveCache(CameraTarget)              9 nœuds   cache CachedCamera + CachedDash, une fois
    |- UpdateSpeedAdditive(CameraTarget)      19 nœuds   courbe -> clamp -> FInterpTo asymétrique
    |- UpdateDashAdditive()                    7 nœuds   recopie BPC_Dash.FOVKickCurrent
    \- ApplyFinalFOV()                        10 nœuds   PlayerFOV + SpeedAdditive + DashAdditive
  ```

  `EventGraph` : **0 nœud** (les 3 events vides posés par la factory ont été supprimés après
  vérification qu'ils n'avaient **aucune** connexion — `§5.66`).
  Compilé en `warnings_as_errors` à chaque étape.

- **Branchement** : `PC_Overdrive.PlayerCameraManagerClass = BP_PlayerCameraManager_C`, relu sur
  le CDO après écriture.

- **`Content/OVERDRIVE/Data/Curves/CF_FOVBySpeed`** — l'asset existe et la référence est câblée
  dans le camera manager. **Ses 3 clés restent à saisir à la main** (voir ci-dessous).

- **Migration du FOV kick du dash (`D73`)** — `BPC_Dash.UpdateFOV` : **9 → 5 nœuds**.
  Supprimés, un par un, après un `assert` sur le compte exact : `GetBaseFOV`,
  `Math|Float|float+float`, `GetCachedCamera`, `SetFieldOfView`.
  **Ce qui reste est la courbe du dash, mot pour mot** :
  `FOVKickCurrent = FInterpTo(FOVKickCurrent, 0.0, DeltaSeconds, TuneDashFOVReturnSpeed)`.
  `StartDash` (37 nœuds, intact) continue de poser `FOVKickCurrent = TuneDashFOVKick`.
  **Aucun autre graphe de `BPC_Dash` n'a bougé** — les 17 graphes recomptés après coup :
  `CacheTuning 53 · IsDashing 3 · CanDash 15 · ComputeDashDir 5 · TryDash 4 · StartDash 37 ·
  DashStep 21 · EndDash 34 · UpdateCharges 22 · UpdateFOV 5 · TickDash 6 · DrawDashDebug 40 ·
  DashStepIfActive 4 · RestoreStateAfterDash 11 · UpdateSurfaceTouch 8 · EventGraph 15 ·
  OnDashPerformed 1`.

- **Valeurs** : `PlayerFOV 100`, `FOVMaxAdditive 25`, `FOVInterpSpeed 6`, `FOVInterpDownScale 0.5`,
  toutes `Instance Editable`, catégorie `Camera|FOV`, posées sur le CDO **et relues**.

---

## Ce qui a été mesuré, et comment

> R12 : rien ici ne repose sur « le graphe a l'air bon ».

| Question | Mesure | Résultat |
|---|---|---|
| Y a-t-il un autre écrivain du FOV ? | Balayage des **41 Blueprints** de `/Game/OVERDRIVE` : `list_graphs` → `find_nodes` → `get_node_infos`, filtre `FieldOfView` sur le `type_id` | **2 occurrences avant**, toutes deux dans `BPC_Dash` (`CacheTuning:GetFieldOfView`, `UpdateFOV:SetFieldOfView`). **Après migration : plus aucun `Set`.** |
| Le camera manager est-il réellement utilisé ? | PIE + `find_actors(BP_PlayerCameraManager_C)` | `…UEDPIE_0_L_Sandbox_Movement…:PersistentLevel.BP_PlayerCameraManager_C_0` **existe** |
| `BlueprintUpdateCamera` s'exécute-t-elle ? | Lecture de `cachedCamera` / `cachedDash` sur l'instance PIE | `FirstPersonCamera` et `Dash` du pawn — donc `ResolveCache` a tourné |
| La formule arrive-t-elle sur la vraie caméra ? | `FirstPersonCamera.fieldOfView` en PIE | **100.593** = `PlayerFOV 100` + `SpeedAdditive 0.593` + `DashAdditive 0` |
| Les clés de la courbe dupliquée sont-elles neutres ? | Le `SpeedAdditive` ci-dessus, à vitesse nulle | **Non : 0.593° au lieu de 0.** Les clés de `ContentIntroCurve` sont encore là |
| Le graphe est-il propre ? | Audit maison : racines exec par **topologie** (`§2.31`), pins `self`, pins d'entrée libres et leur valeur littérale (`§2.28`) | **1 seule racine par graphe**, tous les `self` internes en `Self Object Reference` non connecté (`§2.39`), `ReturnValue = false`, `Clamp.Min = 0.0`, les deux `ComponentClass` aux bons chemins |

**Ce que je n'ai PAS pu mesurer** : le FOV en mouvement et le kick du dash (pas d'input en PIE
pilotée), et le **ressenti**. C'est l'objet de la checklist.

---

## Décisions prises

| Décision | Fichier de doc mis à jour |
|---|---|
| **`BlueprintUpdateCamera` retourne `false`** et écrit le FOV sur le `CameraComponent`, au lieu de remplacer la POV. Retourner `true` court-circuite `CalcCamera` → plus de `GetCameraView` → (1) la rotation monde de la caméra n'est plus synchronisée alors que `bUsePawnControlRotation = true`, ce qui **fige le pitch du dash** (`ComputeDashDir` lit `GetForwardVector(CachedCamera)`) et rejoue la régression que `D37` interdit ; (2) `bEnableFirstPersonFieldOfView` / `82°` / `scale 0.6` ne sont plus poussés dans la vue. Source moteur lue **avant** d'écrire. | `SPEC_CAMERA_JUICE §2.3` (encadré + condition de sortie) · `05_ARCHITECTURE` · `12_PIEGES §6.32` |
| **Clé `FOV_InterpDownScale` créée** (0.5, `[À CALIBRER]`) : `SPEC_CAMERA_JUICE §2.2` demandait « descente = `FOV_InterpSpeed × 0.5` » sans nommer de clé, donc la valeur n'existait nulle part et aurait été un nombre en dur (R3). | `07_TUNING §16` + la ligne « Interp asymétrique » de la spec |
| **Le dash garde sa décroissance dans `BPC_Dash`**, le camera manager ne fait que **lire** `FOVKickCurrent`. La `Timeline TL_DashFOV` de `SPEC_CAMERA_JUICE §4` n'a **pas** été construite : `D73` impose de reporter la courbe **à l'identique**, et la refaire en timeline aurait changé le ressenti validé au J5. | `SPEC_CAMERA_JUICE §2.3` |
| **Les clés de `CF_FOVBySpeed` sont saisies par Louis**, comme les `E_*` et les `S_*`. Aucune factory de `CurveFloat` et `FloatCurve` invisible à la réflexion. L'asset est créé par duplication pour que la référence soit câblée dès maintenant. | `12_PIEGES §5.114` · `07_TUNING §16` |
| **`BPC_Dash.BaseFOV` n'est plus lu par personne** : la variable et son `Set` dans `CacheTuning` sont **laissés en place**. La retirer serait un refactor non demandé (R2) et exposerait à `§2.18`. | ce journal + `SPEC_CAMERA_JUICE §2.3` |

---

## Valeurs modifiées

| Clé | Ancien | Nouveau | Raison |
|---|---|---|---|
| `FOV_InterpDownScale` | *(n'existait pas)* | **0.5** `[À CALIBRER]` | La spec décrivait le comportement sans nommer la clé |

Aucune valeur existante n'a été changée. `Dash_FOVKick` (+12) et `Dash_FOVReturnSpeed` (8.0) sont
**intacts** : c'est la condition posée par `D73`.

---

## Pas fait / reporté

- **Les 3 clés de `CF_FOVBySpeed`** → Louis (impossible par outil).
- **Le commentaire de justification du Tick dans le graphe** → l'outillage ne sait pas créer de
  nœud commentaire (`12_PIEGES §5.115`). Texte à coller ci-dessous.
- **`PlayerFOV` depuis `SG_Settings`** → J24 ; `FOV_Base` sert de défaut, ce que `§2.1` autorise.
- **L'accélération ×3 de l'interp de descente sur `OnSpeedPenaltyApplied`** (`§9`) → non implémentée.
- **Le roulis, les offsets de POV (slide / dash / wall ride)** → hors périmètre (`D73` pour le
  roulis ; les offsets sont bloqués par le `return false`, voir la condition de sortie de `§2.3`).

---

## Texte du commentaire à coller dans `BlueprintUpdateCamera`

> Sélectionner les 4 appels dans le graphe, touche **`C`**, puis coller :

```
SEUL TICK CAMERA AUTORISE DU PROJET (SPEC_CAMERA_JUICE §1 et §2.1, arbitrage D73).
BlueprintUpdateCamera est appelee une fois par frame par APlayerCameraManager.
Justification : le FOV se recalcule chaque frame depuis la vitesse horizontale,
et un seul endroit du projet a le droit d'ecrire le FOV.
FinalFOV = PlayerFOV + SpeedAdditive + DashAdditive (tous additifs).
RETOURNE FALSE, volontairement : on n'ecrase PAS la POV. On ecrit le FOV sur le
CameraComponent puis on laisse APawn::CalcCamera faire le reste. Sinon
UCameraComponent::GetCameraView n'est plus appelee -> plus de synchro
bUsePawnControlRotation (le dash perd son pitch, D37) et plus de parametres
first-person. Detail : SPEC_CAMERA_JUICE §2.3.
```

---

## Checklist de test manuel — pour Louis

### 0. À FAIRE AVANT DE JOUER (2 min) — sinon le test ne veut rien dire

Ouvre `Content/OVERDRIVE/Data/Curves/CF_FOVBySpeed`.
**Il contient encore les clés d'une courbe de tutoriel du moteur** (je n'ai pas pu les lire ni les
écrire — `12_PIEGES §5.114`). Mesuré : elles donnent **+0.59°** à vitesse nulle.

1. Sélectionne **toutes** les clés existantes et supprime-les.
2. Ajoute exactement 3 clés :

   | Time (`uu/s`) | Value (`°`) |
   |---|---|
   | 0 | 0 |
   | 1500 | 0 |
   | 4000 | 25 |

3. Tangentes : clic droit sur les clés 1 et 2 → **interpolation cubique, tangente aplatie**
   (« Auto » convient, « User » + flatten est plus net). La clé 3 en « Auto » : elle plafonne
   d'elle-même au-delà de 4000.
   L'intention est **ease-in** : rien ne bouge jusqu'à 1500 (le sprint cap), puis ça monte.
4. Sauvegarde la courbe.

> Si tu sautes cette étape : le FOV ne bougera quasiment pas et **ce ne sera pas un bug du
> Blueprint**. Le `Clamp(0, 25)` garantit qu'au pire tu prends +25°, jamais plus.

### 1. Le test qui compte (3 min de jeu réel)

| Quoi faire | Ce que tu dois voir / sentir | Chiffre à regarder |
|---|---|---|
| Rester **immobile** | FOV strictement normal, aucun mouvement | `SPEED = 0` au HUD |
| **Marcher** (Shift maintenu, `Speed_Walk` 1000) | **Rien ne doit bouger.** Si le FOV s'ouvre en marchant, la clé à 1500 est mal placée | `SPEED ≈ 100` |
| **Courir** au cap (1500) | Toujours quasiment rien — c'est voulu, le FOV récompense le momentum, pas le déplacement | `SPEED ≈ 150` |
| **Monter en vitesse** (bunny hop, slide, wall ride) au-delà de 2000 | Le FOV s'ouvre **progressivement**, jamais d'un coup | `SPEED 200 → 400` |
| **Atteindre 4000+** | Ouverture maximale, ~125° perçus. Regarde si tu **lis encore le niveau** — priorité n°1 de la spec | `SPEED ≥ 400` |
| **Freiner net** (mur, dégât, arrêt) | Le FOV se referme **plus lentement** qu'il ne s'est ouvert. C'est `FOV_InterpDownScale = 0.5`. La fermeture doit se lire comme « je viens de perdre mon momentum » | — |
| **Osciller** autour de 2500–3500 | **Aucun pompage.** Si l'image « respire », baisse `FOV_InterpDownScale` (0.35) ou `FOV_InterpSpeed` | — |

### 2. Non-régression du dash — le point le plus important (`D73`)

Le dash a été validé manche en main au J5 et je n'ai **pas** le droit de l'avoir changé.

| Quoi faire | Attendu | Si c'est faux |
|---|---|---|
| Dash au sol, à l'arrêt | Le coup de FOV (+12°) est **identique à hier** : sec à l'aller, retour en ~0.3 s | La migration a changé la courbe → me le dire, ne pas retuner |
| **Dash en regardant le ciel, puis les pieds** | Tu pars **dans la direction du regard, pitch compris** | ⚠️ **Le symptôme n°1 à surveiller.** Si le dash devient horizontal, c'est exactement le piège `§6.32` et il faut me le signaler tout de suite |
| Dash **pendant** une course rapide | Le kick du dash **s'ajoute** à l'ouverture de vitesse (ça peut dépasser 135°) | Si le FOV *retombe* à 100+12 pendant le dash, il reste un écrivain concurrent |
| Enchaîner 2 dashs | Le 2ᵉ **repart** du kick plein, pas de cumul infini | — |

### 3. Non-régression générale (30 s)

- L'**arme** en vue première personne a la même taille et la même perspective qu'avant.
- Le **regard souris** répond normalement (pitch et yaw).
- Le **tilt du wall ride** est toujours là et inchangé (je n'y ai pas touché — `D73`).
- Le **flash rouge** d'encaissement et le shake livrés plus tôt aujourd'hui fonctionnent toujours.

### 4. Les deux curseurs à bouger en premier

| Si… | Bouge |
|---|---|
| « ça ouvre trop / j'ai la nausée » | `FOVMaxAdditive` 25 → 18, **pas** `PlayerFOV` |
| « ça ouvre trop tard, je ne sens rien » | La clé 2 de la courbe : 1500 → 1200, **pas** `FOV_MaxAdditive` |
| « ça pompe » | `FOVInterpDownScale` 0.5 → 0.35 |
| « c'est mou, ça met trop de temps à s'ouvrir » | `FOVInterpSpeed` 6 → 9 |

Toute valeur retenue doit revenir dans `Docs/07_TUNING.md §16` (R3).

---

## Vérifications de fin de journée

- [x] Tous les BP recompilés en `warnings_as_errors` (`BP_PlayerCameraManager`, `BPC_Dash`, `PC_Overdrive`)
- [x] Assets sauvegardés et **relus sur le disque** (`git status` les voit)
- [ ] **3 minutes de jeu réel** — c'est le tour de Louis
- [x] Roadmap cochée (`[-]`, pas `[x]` : la courbe manque)
- [x] Tuning à jour
- [ ] **Commit — NON FAIT, volontairement (R10)**
