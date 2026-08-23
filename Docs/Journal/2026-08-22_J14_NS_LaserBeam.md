# Journal — 2026-08-22 (J14) — Le faisceau devient un vrai VFX, et le Tick de l'arme meurt

**Objectif de la session** : premier passage de juice (`04_ROADMAP` J14). Trois chantiers annoncés :
dette `NS_LaserBeam`, feedback d'encaissement, FOV dynamique + `MPC_Global`.

**Ce que la session est réellement** : **la dette J8 est soldée, et rien d'autre n'est commencé.**
Le reste attend le playtest, parce que R10 interdit d'empiler du gameplay non joué.

> ⚠️ **Rien n'a tourné en PIE.** Tout ce qui suit est vérifié dans l'éditeur — compilation Niagara,
> comptage de nœuds, relecture de pins, propriétés du CDO, tailles sur disque. **Aucune de ces
> preuves ne dit que le rayon se voit.** C'est `R12` : le fichier n'est pas le jeu.

---

## Le contexte de départ

Le J14 est du **greenfield quasi total**. Recherche sur tout `Content/` : `MPC_Global`, les `CS_*`,
`CF_FOVBySpeed`, `PP_SpeedLines`, `NS_LaserBeam` et **`BP_PlayerCameraManager` lui-même** n'existent
pas ; `VFX/Niagara/` ne contenait qu'un `.gitkeep`. Seuls les 3 `S_Player_Hurt_0X` sont déjà importés.

> ⚠️ **Un rapport d'exploration m'a annoncé « `MPC_Global` livré au J9 ».** C'était **déduit de la
> doc**, pas mesuré, et c'était faux. Je ne l'ai pas cru parce qu'un `find` coûte deux secondes.
> Leçon : un sous-agent qui lit la doc rapporte fidèlement **ce que la doc promet**, jamais ce que le
> disque contient. Sa colonne « état » est une hypothèse, quel que soit son ton.

## L'arbitrage pris avant d'écrire une ligne — `D73`

`SPEC_CAMERA_JUICE §2.1` exige un **écrivain unique du FOV**. Or le FOV kick du dash (J5) écrit
directement sur `FirstPersonCamera`, et le roulis du wall ride (`D49`) dans la `ControlRotation` —
deux morceaux **validés manche en main**.

Ajouter le FOV par vitesse sans migrer le dash les ferait se battre chaque frame. **Louis a tranché :
on migre le FOV, on ne touche pas au roulis.** La migration du FOV n'est pas un nettoyage, c'est la
condition d'existence de la feature ; celle du roulis serait un refactor gratuit sur du code validé,
que **R2** interdit. Prix assumé et écrit : `SPEC_CAMERA_JUICE §3` reste **fausse dans le jeu**.

## Fait — `NS_LaserBeam`

### Le risque a été levé en premier, pas découvert en route

La question qui pouvait coûter la session : *un outil MCP sait-il écrire un système Niagara ?*
Réponse obtenue en cinq minutes — `NiagaraToolset_System` expose `CreateNiagaraSystem`, `AddEmitter`,
`AddRenderer`, `AddModule`, `AddUserVariables`, `GetStackIssues`. **L'API d'écriture est complète.**

> ⚠️ **Elle ne se voyait pas.** `describe_toolset` renvoyait **2 outils sur 46** : le client de
> secours `Saved/mcp.py` tronque sa sortie à 20 000 caractères dans `main()`. C'est le piège `§5.21`
> une couche plus bas — la troncature est **côté client**, pas côté serveur. Parade : importer le
> module et n'imprimer que les noms (`Saved/j14_probe.py`).

### Le template fait tout le travail

`Templates/Emitters/StaticBeam` — « static » désigne exactement la propriété que `SPEC_COMBAT §2`
demande : **positions figées à l'émission**. `bLocalSpace = false` était déjà le défaut, **vérifié et
non supposé**. `Absolute Beam End`, lui, était à **`false`** : le bout du faisceau aurait été
interprété en espace local. Corrigé.

> ⚠️ **`CompletelyEmpty` est un EMITTER, pas un système**, malgré son nom et son dossier. Deux appels
> perdus. Corollaire : `get_asset_class` avant d'utiliser un asset moteur dont on déduit le type de
> son nom.

| Réglage | Valeur | Source |
|---|---|---|
| `Beam Start` / `Beam End` | liés à `User.BeamStart` / `User.BeamEnd` | `SPEC_COMBAT §3.2` |
| `Absolute Beam Start` / `End` | `true` / `true` (le 2ᵉ était faux) | World Space |
| `Loop Behavior` | `Once` (`NewEnumerator1`, **sondé** par `UEnum_Info`) | — |
| `Loop Duration` + `Lifetime` | **0.35 s** | ex-`LaserDebug_BeamDuration` |
| `Color` / `Beam Width` | liés à `User.BeamColor` / `User.BeamWidth` | R3 |

**Le fondu est gratuit** : `Color.Scale Alpha` du template est **déjà** une courbe sur l'âge du
particule. Je n'ai rien câblé pour l'obtenir.

### `PlayFireFX` — chirurgie, pas réécriture

`read_graph_dsl` rendait `(select bBlockingHit _impactpoint (Collision|BreakHitResult Hit))` — deux
appels au même `Break`, ce que la doc du DSL elle-même désigne comme une faute. **Le graphe réel ne
faisait pas ça** : un seul `Break`, deux pins différents (`ImpactPoint` #5, `TraceEnd` #17). Réécrire
depuis ce texte aurait dupliqué un nœud et cassé une fonction validée manche en main.

D'où : **insertion et recâblage**, en réutilisant les deux sources existantes. 16 connexions,
4 suppressions, **19 → 23 nœuds recomptés**, les deux `PlaySound` intacts.

### Le Tick meurt

`EventTick`, la fonction `UpdateBeam` et les **10 variables** de debug sont supprimées.
`PrimaryActorTick.bStartWithTickEnabled` → `false`, **relu sur le CDO**.

> Le fichier a **maigri de 87 ko**. Mon propre garde-fou dit qu'un asset qui maigrit est suspect —
> ici la baisse est **expliquée et attendue** (une fonction entière et 10 variables en moins), et
> elle est remontée de 2 ko en posant les défauts. Un contrôle qui se déclenche n'est pas un
> verdict : il demande une explication, et ici elle existe.

## Bugs et pièges rencontrés

| Piège | Gravité | Résolu ? |
|---|---|---|
| **`Scale` du `SpawnSystemAtLocation` a pour défaut `(0,0,0)`** → système **invisible**, zéro erreur | 💀 | oui, posé à `(1,1,1)` **avant** tout test — famille `§6.18` |
| `describe_toolset` tronqué **côté client** : 2 outils Niagara visibles sur 46 | 🔴 | oui, `j14_probe.py` |
| Les noms de paramètres diffèrent **dans le même toolset** : `exists(path)` mais `get_asset_class(asset_path)` ; `GetEmitterData(emitterRef)` mais `SetEmitterData(emitter)` | 🟠 | oui, extraction systématique des schémas (`j14_params.py`) |
| `refPath` d'objet exige `/Chemin/Nom.Nom` — la forme sans suffixe est refusée | 🟠 | oui |
| Le CDO ne s'adresse pas par `Blueprint_C:Default__X_C` mais par `get_default_object` | 🟠 | oui |
| `bCanEverTick` / `bStartWithTickEnabled` ne sont **pas** des propriétés racine : ils vivent dans la struct `PrimaryActorTick` | 🟠 | oui |
| `CompletelyEmpty` est un emitter malgré son nom | 🟠 | oui |

> ✅ **Fausse alerte notable** : `get_node_type_pins` renvoie des pins portant des noms de nœuds
> (`K2Node_CallFunction_10..13`) qui **n'existent pas** dans le graphe. Il décrit un nœud
> **hypothétique**. J'ai recompté avant de conclure à une pollution — 19 nœuds, rien d'ajouté.

## Le playtest n°1 — « totalement invisible le beam »

**Diagnostiqué sans faire retester**, parce que la cause était lisible statiquement.

```
CDO        BeamFX = NS_LaserBeam   couleur magenta    largeur 4
CAT (jeu)  BeamFX = None           couleur (0,0,0,0)  largeur 0
```

L'acteur en jeu naît du `ChildActorTemplate`, pas du CDO (`§5.26`). `SpawnSystemAtLocation` recevait
`null` et **ne faisait rien, sans erreur ni warning** — et même spawné, le ruban aurait eu une largeur
de 0 et un alpha de 0. Trois causes empilées, une seule origine.

Correctif : les 3 valeurs écrites **sur le template**, puis le protocole complet de `§5.25` —
écrire → **recompiler le parent** → relire. Elles survivent.

> 💀 **Le piège était déjà écrit, et je l'avais nommé.** `§5.27` décrit exactement ce cas depuis le J8.
> Je l'ai même cité dans ma checklist de test comme *« cause probable si c'est invisible »* — et je
> n'ai pas fait le `get_properties` de dix secondes qui l'aurait désamorcé avant de faire tester.
> **Connaître un piège ne le désamorce pas ; seul le geste le désamorce.** Une checklist qui prévoit
> un échec au lieu de l'empêcher n'est pas de la rigueur, c'est de la prédiction.

## Ce qui reste au J14

- **Feedback d'encaissement** — les 3 `S_Player_Hurt_0X` existent, le slot `HurtSFX` est vide.
  Plus flash écran et `CS_TakeDamage`. C'est ce que la Gate S2 a explicitement dû sauter.
- **FOV dynamique** — `BP_PlayerCameraManager` à créer, `CF_FOVBySpeed`, migration du kick de dash (`D73`).
- **`MPC_Global` + speed lines + dette J9 Heat** — les deux écritures **et** l'échantillonnage.

## Vérifications de fin de session

- [x] `BP_LaserWeapon` recompilé en `warnings_as_errors` — zéro warning
- [x] `NS_LaserBeam` : `GetStackIssues` → 0 erreur, 0 warning
- [x] Graphes relus **après** écriture, nœuds recomptés (23), CDO relu
- [x] Assets sauvegardés, tailles disque relevées
- [ ] **3 minutes de jeu réel — PAS FAITES.** Rien n'a tourné en PIE
- [ ] Roadmap cochée — J14 partiellement
- [ ] Commit — **en attente du playtest de Louis (R10)**
