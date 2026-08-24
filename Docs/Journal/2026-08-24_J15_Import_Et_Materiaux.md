# 2026-08-24 — J15 (1/3) : import du kit modulaire et solde de la dette matériaux

> Deux choses dans la même session : les 16 modules du lot 2 entrent dans UE, et **la dette
> ouverte depuis le lot 1 est soldée** — le kit et les 40 props ne sont plus gris.
> Le blockout de `L_W1_01_Ignition` reste à faire : c'est la suite du J15.

## Livrables

| | |
|---|---|
| Assets importés | `Content/OVERDRIVE/Art/Meshes/Modules/` — **23 `SM_Module_*`, le kit est complet** |
| Masters créés | `Art/Materials/Master/` — `M_Env_Base`, `M_Env_Emissive` |
| Instances créées | `Art/Materials/Instances/` — **13 `MI_Env_*`** |
| Assets modifiés | les **63** meshes d'environnement (23 modules + 40 props), slots assignés |
| Scripts | `Saved/j15_import.py`, `j15_verify.py`, `j15_collision.py`, `j15_masters.py`, `j15_instances.py` (gitignorés) |

## 1. Import — ce qui a été relu, et pourquoi

`unreal-mcp` n'était pas exposé dans la session : passage par le client HTTP de secours
`Saved/mcp.py`. Le listener a répondu du premier coup.

Les 16 assets sont créés sans exception (l'incident `12_PIEGES §5.14` du lot 1 ne s'est pas
reproduit), **et l'état réel du dossier a quand même été relu** : 23 assets, zéro doublon `_1`,
zéro manquant.

Puis relecture **dans le moteur**, module par module, contre le tableau de `SPEC_LEVELDESIGN §3` :

- **les 16 dimensions au uu près** ;
- **les 16 pivots** — `min = (0, 0, 0)` sur les 12 modules à pivot coin, `(−100,−100,0)` /
  `(−200,−200,0)` / `(−200,−500,0)` / `(−200,−900,0)` sur les 4 à pivot bas-centre.
  **C'est la confirmation que la construction en Y négatif dans Blender était juste** : Y a bien
  basculé à l'export et le pivot est tombé sur le coin `Y−` (`12_PIEGES §5.13`) ;
- **les tris** (8 à 48, identiques au compte Blender) ;
- **`bCustomizedCollision = true` sur les 16** : les `UCX_` du FBX sont bien reprises ;
- **Nanite off sur les 16** ;
- **slots nommés par token de `PALETTE.md`**.

**Zéro anomalie.** Le contrôle n'était pas rhétorique : c'est lui qui aurait attrapé un pivot du
mauvais côté, la seule erreur du lot 1 — invisible sur un rendu, invisible dans les dimensions.

## 2. Collision — la vérification qui vaut mieux qu'une lecture de doc

`SPEC_LEVELDESIGN §3` impose `OD_LevelGeo` sur les 16. À l'import, ils arrivent en **`BlockAll`**.

Plutôt que d'écrire le nom du profil et d'espérer, **le témoin a servi de spécification** :
`SM_Module_Platform_800` (lot 1) porte déjà `OD_LevelGeo`. La structure `DefaultInstance` complète
des deux a été comparée **avant** écriture — un seul champ différait, `collisionProfileName`.

Écriture en **read-modify-write** (`set_properties` n'est pas un merge, cf. mémoire
`unreal-mcp-set-properties-json-string`), puis relecture : les 16 `DefaultInstance` sont
**strictement identiques à celle du témoin**, aucune clé perdue. Une égalité de structure entière
prouve à la fois que le profil est posé et que rien d'autre n'a bougé — c'est plus fort que de
relire le seul champ qu'on vient d'écrire.

## 3. La dette du lot 1 — « aucun `MI_` n'existe »

### 3.1 Le master s'appelle `M_Env_Base`, pas `M_Toon_Base`

`SPEC_LEVELDESIGN §5.2.1` dit *« à décliner en `MI_` sur `M_Toon_Base` »*. **Ce nom n'existe nulle
part ailleurs** : `SPEC_ART_DIRECTION §6`, `04_ROADMAP` J22 et le journal des matériaux d'arme
nomment tous le master d'environnement **`M_Env_Base`**. `M_Toon_Base` n'apparaît que comme
*exemple de nommage* dans `06_CONVENTIONS §2`. `M_Toon_Enemy` porte ce préfixe pour une autre
raison : `SPEC_ENEMIES §8` le nomme ainsi.

→ `M_Env_Base` retenu, la ligne de `§5.2.1` est corrigée.

### 3.2 Deux masters, volontairement minimaux

| Master | Domaine | Paramètres |
|---|---|---|
| `M_Env_Base` | Surface / Opaque / **Default Lit** | `BaseColor` (Vector) · `Metallic` 0 · `Specular` 0.2 · `Roughness` 0.75 |
| `M_Env_Emissive` | Surface / Opaque / **Unlit** | `EmissiveColor` (Vector) · `Intensity` 8.0 · `PulseSpeed` 0 · `PulseAmount` 0 |

**Ce qui n'a pas été construit, et pourquoi.** `SPEC_ART_DIRECTION §6` prévoit aussi sur
`M_Env_Base` : `EdgeAccentColor`, `EdgeAccentWidth`, `bEdgeAccent`, `FakeAO_VC`, `TintVariation_VC`.
Ils servent à produire un liseré par masque de position monde — or `§6.1` autorise explicitement
l'autre voie, *« ou par un mesh dédié posé dessus »*, et **c'est celle que le kit emploie déjà** :
les liserés sont des tranches de géométrie avec leur propre slot. Ces cinq paramètres ne piloteraient
donc rien aujourd'hui. `12_PIEGES §6.24` : une clé que personne ne lit est un piège. Ils se poseront
au J22 avec `PP_ToonPost`, s'ils servent.

De même, `M_Env_Emissive` n'expose ni `ScrollSpeed` ni `bUseAlphaMask` : le projet n'a **aucune
texture** et son plafond est de 6 (`§12.4`).

**La chaîne de pulsation est neutre au repos**, sur le modèle de la chaleur de l'arme (`§6.4.3`) :

```
facteur = 1 + PulseAmount × sin( Time × PulseSpeed )
MP_Emissive = EmissiveColor × Intensity × facteur
```

`PulseAmount = 0` ⇒ facteur = 1 exactement. Les 5 instances non pulsées passent par la même chaîne
sans en subir le moindre effet, et il n'y a qu'un seul master à maintenir.

### 3.3 Un `MI_` par token, et pas par rôle

`§5.2.1` nomme les instances par **rôle** (`MI_Env_Floor`, `MI_Env_Wall`…). Problème : les slots des
63 meshes sont nommés par **token** (`M_OD_White_Structure`…), et `MI_Env_Floor` comme `MI_Env_Wall`
valent tous deux `OD_White_Structure`. Assigner par rôle rouvrirait donc une ambiguïté à chaque
mesh — quel `MI_` sur le slot blanc d'une rampe ? d'un portail ?

→ **un `MI_` par token**, correspondance 1:1 avec le nom du slot. C'est aussi ce qu'anticipait le
journal du kit de props : *« assigner 10 `MI_` une fois colore les 40 props d'un coup »*.

**Seule exception, et elle est fondée** : `OD_Red_Traversal` porte trois intensités distinctes.
C'est l'**écart A de `SPEC_LEVELDESIGN §3.1`**, ouvert depuis le 2026-08-19 et jamais tranché —
8.0 sur chaque arête de prop ferait sauter le plafond « max 3 couleurs saturées visibles » de
`§10.1 règle 5`. Les deux instances que l'écart proposait existent maintenant :

| `MI_` | Parent | Token | Intensité |
|---|---|---|---|
| `MI_Env_White_Structure` | `M_Env_Base` | `OD_White_Structure` | — |
| `MI_Env_White_Pure` | `M_Env_Base` | `OD_White_Pure` | — |
| `MI_Env_Grey_Shadow` | `M_Env_Base` | `OD_Grey_Shadow` | — |
| `MI_Env_Grey_Deep` | `M_Env_Base` | `OD_Grey_Deep` | — |
| `MI_Env_Navy_Deep` | `M_Env_Base` | `OD_Navy_Deep` | — |
| `MI_Env_Navy_Ink` | `M_Env_Base` | `OD_Navy_Ink` | — |
| `MI_Env_Red_Danger` | `M_Env_Base` | `OD_Red_Danger` | — |
| **`MI_Env_WallRide`** | `M_Env_Emissive` | `OD_Red_Traversal` | **8.0** — vraies surfaces de wall ride |
| **`MI_Env_Traversable`** | `M_Env_Emissive` | `OD_Red_Traversal` | **2.0** — arêtes de props et de modules |
| **`MI_Env_SpeedWay`** | `M_Env_Emissive` | `OD_Red_Traversal` | 8.0, **pulsé** (`PulseSpeed` 2.0, `PulseAmount` 0.35) |
| `MI_Env_Purple_Primary` | `M_Env_Emissive` | `OD_Purple_Primary` | 3.0 |
| `MI_Env_Purple_Light` | `M_Env_Emissive` | `OD_Purple_Light` | 3.0 |
| `MI_Env_Sun_Warm` | `M_Env_Emissive` | `OD_Sun_Warm` | 3.0 |

**`OD_Red_Danger` est LIT, pas émissif** — décision de cette session. `§5.2 règle 2` est explicite :
*« un signal se lit par saturation, pas par luminosité ; sur fond clair l'émissif délave »*. Un
`Hazard_400` unlit à 8.0 serait moins lisible qu'un rouge sombre saturé posé au sol. Seuls la
traversée (que `§5.2.1` appelle nommément *« liseré émissif »*) et la signalétique sont émissives.

`MI_Env_Goal` n'est pas créé : `BP_LevelEndTrigger` n'existe pas encore (c'est la suite du J15).

### 3.4 Assignation

**63 meshes, 11 tokens distincts, 0 slot orphelin.** Règle appliquée : le slot donne le `MI_`, sauf
`M_OD_Red_Traversal` sur `SM_Module_WallRide_1600/3200` qui reçoit `MI_Env_WallRide` (8.0) au lieu
de `MI_Env_Traversable` (2.0). Les 4 slots de `SM_Weapon_LaserPistol` ne sont pas touchés.

`MI_Env_SpeedWay` n'est assigné à **aucun** mesh : c'est un override à poser par instance dans un
niveau, sur les plateformes du chemin rapide. C'est du level design, pas de l'asset.

## 4. Vérifié

- **Les 4 pins de `M_Env_Base` et le pin émissif de `M_Env_Emissive` relus un par un** —
  `MP_BaseColor` ← `VectorParameter` (sortie `RGB`), `MP_Metallic` / `MP_Specular` / `MP_Roughness`
  ← leurs `ScalarParameter`, `MP_EmissiveColor` ← le `Multiply` final. `MP_EmissiveColor` de
  `M_Env_Base` et `MP_BaseColor` de `M_Env_Emissive` sont vides, comme voulu.
- **Les 13 `MI_` relus** : parent correct, scalaires corrects, et surtout **couleurs en linéaire**.
  Le contrôle discriminant : `MI_Env_White_Structure` rend `(0.8469, 0.8632, 0.9047)`. Si la
  conversion sRGB → linéaire avait été oubliée, on lirait `(0.929, 0.937, 0.957)` — trois fois
  l'erreur que `PALETTE §8` et le journal des matériaux d'arme annoncent, et qui ne lève aucune
  erreur (`set_vector_parameter` écrit tel quel).
- **Les 63 meshes relus slot par slot** après assignation : aucun non conforme.
- **Sur le DISQUE, pas par l'outil** (`12_PIEGES §5.77`) : `git status` voit les 13 `MI_`,
  les 2 masters, les 23 modules et les 40 props. C'est le contrôle qui manquait au J12 et qui avait
  laissé trois confirmations menteuses passer.

## 5. Ce qui n'est PAS vérifié

**L'aspect.** Aucun outil ne rend la vue de jeu (`12_PIEGES §5.117`). Sont donc invérifiables ici :
l'intensité du rouge (l'écart A, précisément ce que la doc dit de tester en jeu), la lisibilité du
violet sur les portails, et le fait que l'Unlit ne « troue » pas la scène éclairée. **Checklist de
test pour Louis en fin de journal.**

Non fait non plus : `PP_ToonPost` (J22, non demandé), `BP_LightingRig` (dette du lot 1 toujours
ouverte), et l'arbitrage de l'écart E — les 8 bâtiments sont toujours dans `Props/`.

## 6. Piège consigné

`12_PIEGES §5.148` : l'entrée non nommée d'une expression de matériau s'appelle `"None"`, et un
master à moitié câblé passe quand même `exists()` — donc un script gardé sur l'existence n'est pas
rejouable après un échec en cours de route.

## 7. Checklist de test — pour Louis

Poser quelques modules dans `L_Sandbox_Movement` et regarder, dans cet ordre :

1. **Les blancs ne sont pas gris.** Un `Floor_1600` doit être franchement clair sous le soleil.
   S'il est terne, c'est la conversion linéaire qui est en cause, pas la lumière.
2. **Le rouge des `WallRide` (8.0) vs celui d'un `Block_200` (2.0).** C'est l'arbitrage à trancher :
   est-ce que 2.0 se voit encore à 3000 uu/s, et est-ce que 8.0 sur un mur n'éblouit pas ?
   Ce sont les deux seules valeurs à bouger — dis-moi lesquelles.
3. **Le violet des portails** : lisible de loin, ou faut-il monter au-dessus de 3.0 ?
4. **`Hazard_400`** : les hachures diagonales se lisent-elles au sol, ou le contraste
   `Red_Danger` / `Navy_Ink` est-il trop faible en plein soleil ?
5. **Les Unlit ne doivent pas faire « autocollant »** posés à côté d'une surface éclairée.
   Si c'est le cas, le repli est de repasser les accents sur `M_Env_Base` avec un émissif faible.
