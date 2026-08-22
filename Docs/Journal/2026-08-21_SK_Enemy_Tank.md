# Journal — 2026-08-21 — Asset : `SK_Enemy_Tank` (mesh + export)

**Objectif** : demande directe de Louis après validation du Shooter — *« je veux vraiment ce
sentiment de personnage massif et tanky »*. Travail d'art en avance : le Tank n'a pas de jour de
roadmap avant le J15, et aucun Blueprint n'a été touché.

---

## Fait

- **Modèle** `SK_Enemy_Tank` — **2200 tris**, `94,0 × 180,0 × 360,0 uu` **natifs**,
  ratio L/H **0.500** (fiche `SPEC_ART_DIRECTION §9.3` : 0.50).
  Avec `MeshScale 1.44` : **`135 × 259 × 518 uu` en jeu**, contre `260` d'épaules et `520` de haut
  demandés par la fiche. Budget de tris de la fiche : 2500–4000 — **on est en dessous**, et c'est
  un bon signe, pas un manque : la lecture du Tank tient dans sa masse, pas dans son détail.
- **Troisième variante du même kit.** Le Tank retire au Grunt ses **épaulettes, mains, pieds** et
  **tout son ambre**, épaissit le reste (**en X et Y uniquement**, jamais en Z — `§5.92`), et greffe :
  épaulières **en trois couches**, plastron clair coupé d'une gorge sombre, col, jupe blindée,
  poings de slam, bottes, genouillères, liserés ambre épais, visière à **trois émissifs**
  (deux points + une barre), et le **cœur pulsant dorsal**.
- **Aucun os touché.** FBX **identique au Grunt sur les 34 nœuds** (0 écart de translation),
  33 clusters, `UnitScaleFactor = 1`, aucun nœud à échelle non unitaire.
- **Le point faible est modélisé, pas seulement prévu.** `SPEC_ENEMIES §4` place
  `WeakPointHitbox` sur un socket `back` : le cœur `OD_Amber_Heat` est donc **dans le dos**, mesuré
  à centre local `(−41 · 0 · 278)`, rayon `14` → en jeu `(−59 · 0 · 400)`, rayon `20`.
  Il est serti dans un logement `Navy_Ink` qui l'encadre, et les épaulières le cadrent de chaque côté :
  vu de dos, c'est le seul point lumineux de la silhouette.
- **Les 3 clips `A_Tank_SlamWindup` / `_Slam` / `_Stagger` sont exportés** — 306 courbes chacun,
  comme la référence. **La dette du J12bis est soldée** : les 12 clips du `.blend` existent en FBX.
- **Planche** dans `Art_Source/Preview/` : `tank_01_hero` · `02_front` · `03_side` · `04_back`
  (le cœur) · `05_head` · `06_greyscale` · `07_windup` (le télégraphe, bras levés) ·
  **`08_trio`** — les trois archétypes **à leur taille réelle de jeu**, le Tank rendu à `1.44`.
- **Kit reproductible** : `build()` dans le datablock texte **`od_tank`**.

## Pas fait / reporté

- **Import dans UE** : rien n'a été écrit dans `Content/`.
- ⚠️ **Le socket `back` n'existe pas sur `SKEL_Enemy_Humanoid`.** À créer sur `spine_04` avant de
  brancher `WeakPointHitbox`, sinon la sphère se pose à l'origine de l'acteur et le point faible
  est un mensonge — `12_PIEGES §6.23` par un autre chemin. **Noté dans `07_TUNING §13` et la roadmap.**
- `BP_Enemy_Tank`, `ST_Enemy_Tank`, `DA_Enemy_Tank`, `MI_Enemy_Tank_*` : gameplay, plus tard.
- **Le Tank a 5 slots de matériau** (contre 3 au Grunt) : `Grey_Deep` et `Amber_Heat` sont neufs.
  Il faudra donc **2 `MI_` de plus** côté UE, et c'est le slot `Amber_Heat` que la pulsation animera.

## Décisions prises

| Décision | Fichier de doc mis à jour |
|---|---|
| **Le Tank est BICOLORE, pas clair-gris.** La fiche demandait `OD_Grey_Deep` dominant ; ça contredisait `SPEC_ENEMIES §2.1`, `§9.1` (*« les ennemis sont des silhouettes foncées »*) et surtout `PALETTE.md`, **qui prime sur les specs en matière de couleur** et réservait ce token aux ombres portées. Retenu : masse `Navy_Deep`, **grandes plaques** `Grey_Deep`. Le Tank reste le seul des trois à être bicolore, donc le bénéfice de la fiche est gardé | `SPEC_ART_DIRECTION §9.3` (encadré) + `PALETTE.md` — **question posée à Louis, il a tranché** |
| `OD_Grey_Deep` reçoit un usage « plaques d'armure du Tank » **et un interdit** : « couvrir un ennemi entier » | `PALETTE.md §2` |
| **`MeshScale = 1.44` est conservé** — le seul du projet. C'est la hauteur qui rend le Tank identifiable à 4000 uu, et étirer les os pour l'obtenir aurait coûté une pose de référence divergente et un Physics Asset propre (`§5.85`, `§5.83`) | `SPEC_ART_DIRECTION §9.5`, `07_TUNING §13` |
| `CapsuleRadius 95` et non 130 : la capsule couvre le **corps**, pas l'envergure. Les épaulières et les poings débordent volontairement — une capsule à l'envergure ferait un mur invisible | `07_TUNING §13`, **À CALIBRER** |
| Les jambes sont raccourcies **optiquement** (jupe plus basse, bottes plus hautes), pas en déplaçant des os | ici |

## Valeurs modifiées

Aucune valeur existante touchée. **Ajout** d'un bloc « Silhouette du Tank » au `07_TUNING §13`
(6 clés + le point faible), toutes `[À CALIBRER]`, **aucune posée dans UE**.

## Ressenti de playtest

**Non évaluable par l'agent (R8).** Ce qui est mesuré : ratio, tris, poids, contact au sol,
identité des os, conformité des vertex colors. Ce qui ne l'est pas : est-ce qu'un Tank **impose une
décision** quand on arrive dessus à 3000 uu/s, et est-ce que son télégraphe de slam se lit d'assez
loin. Ça se juge manche en main, avec le mesh importé.

## Bugs rencontrés

| Bug | Gravité | Corrigé ? |
|---|---|---|
| `graft()` emprunté à `od_shooter` lit **le `VCOL` d'`od_shooter`**, pas celui d'`od_tank` : `KeyError` sur les deux nouveaux matériaux | 🟠 | oui — `12_PIEGES §5.93` |
| Trio rendu **entièrement blanc** : `clip_end` vaut `1000` par défaut, or reculer la caméra à 1500 uu pour cadrer trois personnages la dépasse | 🟠 | oui — ajouté à `§5.90`, qui portait déjà un rendu blanc d'une autre cause |
| Première passe : les deux épaulières se rejoignaient au centre en **une seule dalle** qui avalait le torse, et tout le haut du corps était un aplat clair | 🟠 | oui — épaulières séparées, mises en trois couches, masse repassée en foncé |
| Deuxième passe : de profil, l'épaulière **masquait la tête** — le Tank lisait comme un frigo | 🟠 | oui — profondeur réduite, crête déplacée vers l'extérieur |
| Poings plus larges que les épaules (ratio 0.56 au lieu de 0.50) | 🟠 | oui, mesuré et ramené à 0.500 |

**Aucun de ces quatre derniers n'aurait été vu sans regarder une image** : les chiffres étaient
verts à chaque passe. C'est `12_PIEGES §5.46` dans sa forme générale — *un angle qui a l'air bon
dans un dict ne prouve rien sur une silhouette.*

## Demain

- Retour de Louis sur la planche → corrections **avant** import UE.
- Créer le socket `back` sur le squelette, puis importer les trois meshes d'un coup.
- Côté gameplay, le J13 reste entier : `BP_Enemy_Grunt` + FSM, `BP_Enemy_Shooter` + StateTree +
  `BP_EnemyProjectile`, `DA_Enemy_Grunt` / `_Shooter`.

---

## Checklist de validation manuelle (R8) — à faire par Louis

- [ ] `tank_08_trio` : les trois à leur taille de jeu. Le Tank **impose-t-il** ? Est-ce que les
      trois silhouettes se distinguent sans lire un seul détail ?
- [ ] `tank_04_back` : le cœur ambre dit-il **« tape ici »** sans qu'on ait besoin de l'expliquer ?
- [ ] `tank_07_windup` : bras levés, le télégraphe se voit-il **de loin** ? (c'est le plus long du jeu)
- [ ] `tank_06_greyscale` : la bicoloration tient-elle **sans la couleur** ?
- [ ] `tank_03_side` : de profil c'est un bloc — voulu (« mur »). Trop, ou juste ?
- [ ] Le gris des plaques est-il trop clair sur fond blanc ? **C'est le seul réglage à un mot** :
      `M_OD_Grey_Deep` dans `od_tank`, ou repli sur `OD_Grey_Shadow` / un navy plus clair.

**Le curseur si ça cloche** : tout est dans `od_tank` — `FAT` pour l'épaisseur, `tank_pieces()`
pour chaque volume. `build()` reconstruit tout depuis le Grunt, il n'y a rien à défaire à la main.

## Vérifications de fin de journée

- [x] Tous les BP recompilés, zéro warning — *sans objet, aucun Blueprint touché*
- [ ] 3 minutes de jeu réel — **impossible : le mesh n'est pas importé**
- [x] Roadmap cochée — mesh du Tank, et la dette « 6 clips » du J12bis **soldée**
- [x] Tuning à jour — bloc « Silhouette du Tank » + le point faible dorsal, tout en `À CALIBRER`
- [x] Registre des pièges alimenté — `§5.93`, et `§5.90` complété d'une seconde cause
- [x] Palette à jour — `OD_Grey_Deep` a un usage ennemi **et un interdit**
- [ ] Commit fait — **en attente de la validation de Louis (R10)**
