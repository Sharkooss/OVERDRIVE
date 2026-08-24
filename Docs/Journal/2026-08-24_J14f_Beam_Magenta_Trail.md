# Journal — 2026-08-24 — J14f

**Objectif (roadmap)** : fermer les trois derniers points du J14 — sortir `NS_LaserBeam` du ruban
additif, imposer **un seul** magenta joueur, et livrer `NS_Dash_Trail`.

Branche `feat/j14-juice`. **Rien n'est commité** (R10).

---

## Fait

### 1. `M_VFX_Beam` — le master des rubans

`Content/OVERDRIVE/VFX/Materials/M_VFX_Beam` · 24 expressions · `MD_Surface` /
**`BLEND_Translucent`** / `MSM_Unlit` / `TwoSided` / `bUsedWithNiagaraRibbons`.
Une instance : `MI_VFX_Trail`.

```
v        = |TexCoord0.g − 0.5| × 2                    ← 0 au centre du ruban, 1 aux deux bords
t        = SmoothStep(CoreWidth, CoreWidth + OutlineWidth, v)
rgb      = Lerp(ParticleColor.rgb, OutlineColor, t)   ← cœur saturé, liseré navy
Emissive = rgb × Intensity
edge     = 1 − SmoothStep(1 − SoftEdge, 1, v)
Opacity  = edge × ParticleColor.A × Fade
```

Le renderer de `NS_LaserBeam` pointe désormais dessus, au lieu de
`/Niagara/DefaultAssets/DefaultRIbbonMaterial` — relu **`BLEND_Additive`**, donc délavé sur une
ville blanche en plein jour (`SPEC_VFX §7.1`, `12_PIEGES §5.126`).

**Deux choses mesurées plutôt que recopiées de `M_VFX_Unlit` :**

- **`ParticleColor`, pas `VertexColor`.** J'ai lu le graphe de `DefaultRIbbonMaterial` avant
  d'écrire le mien : c'est `MaterialExpressionParticleColor` qu'un ruban Niagara consomme.
- **Le masque est linéaire en `V`, pas radial.** Sur un ruban, `UV.g` traverse la largeur. Le
  contour de `§1.1` règle 2 devient donc **le liseré du faisceau** — précisément ce qu'il faut pour
  le lire devant un mur blanc.

**Vérification du log après chaque écriture de matériau (`§5.130`), avec sonde discriminante :**

| Phase | État posé | `LogMaterial: Warning` |
|---|---|---|
| FAUTIF (volontaire) | `MD_DeferredDecal` + `BLEND_Opaque` | **2** — *« Default Material will be used in game »* |
| BON | `MD_Surface` + `BLEND_Translucent` + `MSM_Unlit` | **0** |

Sans cette sonde, « 0 warning » n'aurait rien prouvé. Sur toute la session, ces 2 warnings
volontaires sont les **seules** lignes `LogMaterial` du log.

**Non-régression de `NS_LaserBeam`** — empreinte JSON complète avant/après (système, émetteur,
renderer, 4 User Params, topologie des 4 scripts) : **390 champs comparés, 5 diffèrent.**

```
/rendererData/Material/refPath        DefaultRIbbonMaterial  →  M_VFX_Beam
/userVariables[0]/.../r  .g  .b       0.910/0.200/0.431      →  0.807/0.033/0.156
/userVariables[0]/description         (mention de l'ancienne valeur ajoutée)
```

Relus explicitement en plus : `Absolute Beam Start` / `Absolute Beam End` = `true`,
`Loop Duration` = 0.35, `Lifetime` = 0.35, `bLocalSpace` = `false`, `Beam Width` ← `User.BeamWidth`,
`Color` ← `User.BeamColor`. Compilation `UpToDate`, **0 erreur / 0 warning**.

### 2. Un seul magenta joueur

Arbitrage appliqué : **`PALETTE.md §8` fait autorité** (`D3`), R3 interdit deux vérités.
Valeur retenue **`(0.806952, 0.033105, 0.155926)`** ; l'ancienne `(0.910, 0.200, 0.431)` était le
HEX ÷ 255, une conversion fausse.

Balayage de **260 assets** de `/Game/OVERDRIVE` (36 CDO lisibles, 8 portant au moins une
`LinearColor`). **Deux** Blueprints portaient la mauvaise valeur, aucun autre :

| Porteur | Propriété | État avant |
|---|---|---|
| `BP_LaserWeapon` (CDO) | `beamColor` | ❌ ancienne |
| `BP_LaserWeapon` (`…_CAT` sur `BP_PlayerCharacter`) | `beamColor` | ❌ ancienne |
| `BP_TargetDummy` (CDO) | `debugHitSphereColor` | ❌ ancienne |
| `BP_TargetDummy` ×7 **placés** dans `L_Sandbox_Movement` | `debugHitSphereColor` | ❌ ancienne |
| `NS_LaserBeam` | `User.BeamColor` | ❌ ancienne |
| `WBP_Hitmarker` | `hitmarker_KillColor` | ✅ déjà bonne |

**11 porteurs écrits et relus un par un.** Zéro instance de `BP_LaserWeapon` en niveau.
Les 7 dummies placés portaient chacun leur **copie** de l'ancienne valeur : `§5.127` confirmé par
mesure (le CDO changé ne les a pas suivis).

⚠️ **Mesuré avant d'écrire sur l'asset validé** : `AddUserVariables` sur un nom **existant**
écrase le défaut, il ne duplique pas. Testé sur une copie jetable de `NS_LaserBeam`
(4 variables avant → 4 après), supprimée ensuite. `NS_LaserBeam` n'a jamais servi de cobaye.

### 3. `NS_Dash_Trail`

`Content/OVERDRIVE/VFX/Niagara/NS_Dash_Trail` — 1 émetteur `Trail`, CPU, `Once`,
`Ribbon Renderer` sur `MI_VFX_Trail`, `CurveTension = 0.5`.
Template moteur `LocationBasedRibbon` (aucun module de spawn : `SpawnRate`, `ScaleRibbonWidth`
et `ScaleColor` ajoutés).

| User Param | Valeur | Source |
|---|---|---|
| `TrailColor` | `(0.806952, 0.033105, 0.155926, 1)` | `PALETTE.md §8` |
| `TrailWidth` | 40 uu | `SPEC_VFX §2.4` |
| `TrailLife` | 0.20 s | le « + 0.2 s fade » de `SPEC_VFX §2.4` |
| `TrailDuration` | 0.16 s | **= `Dash_Duration`** (`07_TUNING §8`) |
| `TrailSpawnRate` | 120 /s | **décidé ici** — la spec dit « 1 ribbon » sans cadence |

**Le fondu se fait sans courbe** : `Ribbon Width Scale` et `Scale Alpha` reçoivent le dynamic input
`OneMinusFloat(Particles.NormalizedAge)`. Le ruban s'affine et s'efface linéairement.
C'est la parade au fait qu'aucun outil ne sait remplir un `CurveFloat` (`§5.114`).

⚠️ **`bLocalSpace = false`, à l'opposé de `§5.133`, et c'est le bon choix.** La règle
« `SpawnSystemAttached` exige `bLocalSpace = true` » a été écrite pour le **muzzle**, un flash qui
doit rester collé à l'arme. Une **traînée** demande l'inverse : les points du ruban doivent rester
**derrière** le joueur. À `true`, ils seraient tous écrasés sur le composant et il n'y aurait plus
de traînée du tout. L'exception est ajoutée au piège.

**Câblage — `BPC_Dash.StartDash`, chirurgie pure : 41 → 46 nœuds.**

```
… → SetbSurfaceTouchedSinceDash → SpawnSystemAtLocation(NS_Dash, J14b)
                                    → [NEUF] SpawnSystemAttached(NS_Dash_Trail)
```

La seule connexion d'exec neuve part du pin `then` de `SpawnSystemAtLocation`, **qui était libre**
(c'est la queue de la branche `bAccepted`). Carte d'exec relevée avant **et** après : identique à
cette arête près. **Aucune** logique de charges, de cooldown, de vélocité ou de FOV n'est touchée.
Les **17 autres graphes recomptés à l'identique**, `assert` dans le script.
Compilation `warnings_as_errors` : verte.

---

## Pas fait / reporté

- `M_VFX_Mesh_Unlit` et `M_VFX_Distortion` (`SPEC_VFX §7`) : toujours absents, aucun système ne les
  demande.
- `GlowFalloff` et `ScrollSpeed` sur `M_VFX_Beam` : listés par la spec, inutiles aux deux rubans du
  jour. Ajout borné le jour où un système les réclame.

---

## Décisions prises

| Décision | Fichier de doc mis à jour |
|---|---|
| Le magenta joueur est `(0.806952, 0.033105, 0.155926)` — la palette gagne, une seule vérité (R3) | `07_TUNING §16` (2 clés + historique), `04_ROADMAP` J14b |
| `M_VFX_Beam` : masque linéaire en `V` + `ParticleColor`, défauts penchés vers le cœur (`CoreWidth 0.60`) parce que le faisceau ne fait que 4 uu | `07_TUNING §16`, `SPEC_VFX §7` |
| La traînée de dash part de la `CapsuleComponent`, décalage local `(0, 0, −40)` — **aucune source ne le disait** | `07_TUNING §16`, `SPEC_VFX §2.4` |
| `TrailSpawnRate = 120 /s` au lieu des 60 /s de la recette C : à 5625 uu/s, 60 /s donne un point tous les 94 uu | `07_TUNING §16` |
| Une traînée reste en **world space** ; l'exception à `§5.133` est écrite | `12_PIEGES §5.133`, `SPEC_VFX §2.4` |

## Valeurs modifiées

| Clé | Ancien | Nouveau | Raison |
|---|---|---|---|
| `LaserDebug_LineColor` | `(0.910, 0.200, 0.431)` | `(0.806952, 0.033105, 0.155926)` | `PALETTE.md §8` fait autorité |
| `TargetDebug_HitSphereColor` | `(0.910, 0.200, 0.431)` | `(0.806952, 0.033105, 0.155926)` | doit rester identique à la précédente |
| `M_VFX_Beam.CoreWidth` / `.OutlineWidth` | — | `0.60` / `0.25` | clés neuves |
| `MI_VFX_Trail.CoreWidth` / `.OutlineWidth` / `.SoftEdge` | — | `0.45` / `0.35` / `0.12` | ruban large → contour plus épais |
| `TrailWidth` / `TrailLife` / `TrailDuration` / `TrailSpawnRate` | — | `40` / `0.20` / `0.16` / `120` | clés neuves |
| `DashTrailOffset` | — | `(0, 0, −40)` | clé neuve, décidée faute de source |

## Bugs rencontrés

| Bug | Gravité | Corrigé ? |
|---|---|---|
| **Mon erreur** : `j14f_23.py` lisait *et* écrivait ; relancé 3 fois pour lire la suite de sa sortie, il a **triplé** `SpawnRate`, `ScaleRibbonWidth` et `ScaleColor` dans `NS_Dash_Trail`. Zéro erreur, zéro warning, stack valide — le débit aurait été ×3 et le fondu au cube | 💀 | ✅ 6 doublons supprimés, topologie relue (`§5.143`) |
| `GetSystemCompileState` expirait à 120 s **six fois d'affilée** sur `NS_Dash_Trail`, alors que `NS_LaserBeam` répondait en 0.8 ms | 🟠 | ✅ `save_assets` force le flush, la réponse revient immédiatement (`§5.144`) |
| `SetStackInputData` refusait le pin imbriqué `"Value"` d'un `OneMinusFloat` — il s'appelle `Float` | 🔴 | ✅ sondé par `GetDynamicInputChain` (`§5.145`) |
| Le serveur MCP ne répondait pas au démarrage de session : l'éditeur venait d'être lancé et n'avait pas fini de charger le projet (port 8000 ouvert après ~170 s) | ⚪ | ✅ attente active sur le port |

## Observation non expliquée

`NS_Dash_Trail` garde `/Niagara/DefaultAssets/DefaultRIbbonMaterial` dans ses **dépendances de
package**, alors que son unique renderer pointe bien sur `MI_VFX_Trail` (relu deux fois).
`NS_LaserBeam`, lui, a perdu cette dépendance après le changement. Résidu du template
`LocationBasedRibbon` ; re-poser le matériau puis re-sauver ne l'efface pas.
**Ce qui rend est `RendererProperties.Material`** — aucun impact attendu, mais c'est écrit pour que
personne ne le redécouvre comme un bug.

## Ce que je n'ai PAS pu vérifier

- **Aucun pixel.** `CaptureViewport` ne rend pas la vue de jeu (`§5.117`). Ni le faisceau, ni la
  traînée, ni la nouvelle saturation du magenta n'ont été vus.
- **La traînée se voit-elle en vue subjective ?** C'est le vrai risque du point 3 et je ne peux pas
  le trancher.
- La lisibilité du liseré navy sur un faisceau de **4 uu** : à distance il peut ne rester que du
  sombre. Curseur : `BeamWidth`, puis `CoreWidth`.

---

## Checklist de test manuel pour Louis (R8)

**Sandbox `L_Sandbox_Movement`.**

1. **Le faisceau, contre un mur blanc.** Tire vers un mur clair en plein soleil, puis vers un mur à
   l'ombre, puis vers le ciel. Avant, le rayon disparaissait contre le mur. Il doit maintenant se
   lire dans les **trois** cas. Si le trait paraît **trop sombre / presque noir** : le contour mange
   le cœur → monter `BeamColor`… non, monter **`M_VFX_Beam.CoreWidth`** (0.60 → 0.75) ou
   `BP_LaserWeapon.BeamWidth` (4 → 6).
2. **La saturation du magenta.** Tire une fois en regardant le muzzle *et* le faisceau : ils
   doivent désormais être **exactement la même teinte**. C'est le point de l'arbitrage. Si le
   nouveau magenta te déplaît, le retour arrière est 3 valeurs — dites dans `07_TUNING §16`.
3. **La traînée de dash.** Dash **latéral** en regardant sur le côté, puis dash **arrière** en
   regardant devant. Questions : (a) est-ce qu'on la voit ? (b) est-ce qu'elle gêne le centre de
   l'écran (zone sanctuarisée 40 % × 40 %, `D22`) ? (c) est-ce qu'elle traîne trop longtemps ?
   - on ne la voit pas → `BPC_Dash.DashTrailOffset` (0,0,−40) vers (0,0,−20), ou `TrailWidth` 40 → 60
   - elle gêne → `DashTrailOffset` vers (0,0,−60), ou `TrailWidth` 40 → 25
   - elle pend après le dash → `TrailLife` 0.20 → 0.12
   - elle est saccadée → `TrailSpawnRate` 120 → 200
4. **Non-régression du dash.** Enchaîne 10 dashs au sol et en l'air : nombre de charges, cooldown,
   règle « un dash par contact de surface » (`D57`) et kick de FOV doivent être **identiques**
   à hier. Si quoi que ce soit a bougé là-dessus, c'est une régression et il faut me le dire.
5. **Non-régression du tir.** Le muzzle reste accroché au pistolet, le décal se pose sur les murs
   et pas sur les ennemis, le hitmarker et le son sont inchangés.

---

## Vérifications de fin de journée

- [x] Blueprints recompilés en `warnings_as_errors`, zéro warning
- [x] Log moteur relu après **chaque** écriture de matériau, avec sonde discriminante
- [x] Recomptage de nœuds : `BPC_Dash` 18 graphes, 17 intacts, `StartDash` 41 → 46
- [x] Diff avant/après de `NS_LaserBeam` : 390 champs, 5 diffèrent, tous voulus
- [x] Tous les assets sauvegardés et relus sur disque (`is_dirty = false` partout)
- [x] Roadmap cochée · Tuning à jour · `SPEC_VFX` à jour · 4 pièges consignés
- [ ] **3 minutes de jeu réel** — pour Louis
- [ ] **Commit** — après son retour (R10)
