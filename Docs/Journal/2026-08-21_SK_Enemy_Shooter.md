# Journal — 2026-08-21 — Asset : `SK_Enemy_Shooter` (mesh + export)

**Objectif (roadmap)** : la ligne « mesh du Shooter » du **J13**, demandée par Louis
(*« dans blender fais-moi le shooter »*). Aucun Blueprint touché : le `BP_Enemy_Shooter`,
le StateTree et le projectile restent entiers pour le J13.

---

## Fait

- **Modèle** `SK_Enemy_Shooter` — **1688 tris**, `60,2 × 114,9 × 360,0 uu`, ratio L/H **0.319**
  (fiche `SPEC_ART_DIRECTION §9.3` : 0.32). Budget de la fiche : 1500–2500 tris.
  Silhouette **asymétrique**, visière en **barre horizontale**, coque `OD_Navy_Deep`,
  canon en `OD_Navy_Ink`, **un seul** accent ambre, sur la bouche du canon.
- **C'est une variante du kit du Grunt, pas un second personnage.** Le Grunt est un assemblage de
  **50 pièces rigides** (1 os + 1 matériau chacune). Le Shooter en **retire 17** — les 8 pièces du
  bras droit et **les 9 pièces ambre** (chevron de torse, anneaux de bras, de cuisses, de mollets,
  œil) — en **amincit** le reste, et en **greffe 8** : culasse, capot, col, tube, collier, bouche,
  liseré ambre, visière.
- **Aucun os touché, aucune pose de référence divergente.** Les 3 archétypes partagent
  `SKEL_Enemy_Humanoid` ; le FBX du Shooter est **identique à celui du Grunt sur les 34 nœuds**
  (0 écart de translation), 33 clusters de skin, `UnitScaleFactor = 1`, aucun nœud à échelle
  non unitaire. Le Physics Asset et les hitboxes du Grunt lui sont donc réutilisables.
- **Le canon suit la chaîne du bras** (`upperarm_r` → `lowerarm_r` → `hand_r`), en 7 pièces rigides
  décalées vers l'intérieur et vers l'avant dans le repère de chaque os. Conséquence voulue :
  en pose de repos c'est un bras lourd qui **descend plus bas que le poing gauche** ; en pose de tir
  (`A_Shooter_Telegraph` frame 24, où la chaîne s'aligne sur `+X`) c'est un tube braqué sur le
  joueur, **l'âme du canon face à lui, en ambre**. Vérifié en rendu dans les deux poses.
- **Les 3 clips `A_Shooter_Telegraph` / `_Fire` / `_Recover` sont exportés** — ils existaient depuis
  le 2026-08-20 et n'étaient jamais sortis (dette notée au J12bis). **306 courbes chacun**, comme
  la référence `A_Grunt_Charge`.
- **Planche de validation** dans `Art_Source/Preview/` : `shooter_01_hero` · `02_front` · `03_side`
  (côté canon) · `04_back` · `05_head` · `06_greyscale` · `07_fire` · **`08_vs_grunt`**
  (les deux archétypes côte à côte, à la même focale).
- **Le kit est reproductible** : `build()` dans le datablock texte **`od_shooter`** du `.blend`
  reconstruit le Shooter depuis le Grunt en un appel. Le kit du Grunt, lui, n'avait jamais été
  sauvegardé — seule sa bibliothèque `od_lib` l'était.

## Pas fait / reporté

- **Import dans UE** : pas fait. Le réimport d'un skeletal est **manuel** (`12_PIEGES §5.85`/`§5.86`),
  et R10 veut le retour de Louis avant tout commit. Rien n'a été écrit dans `Content/`.
- `BP_Enemy_Shooter`, `ST_Enemy_Shooter`, `BP_EnemyProjectile`, `DA_Enemy_Shooter` : **J13 gameplay**.
- **Le Tank** : ses 3 clips restent non exportés, son mesh n'existe pas.
- **Aucun matériau créé** : le Shooter réutilise les 3 du Grunt, donc les mêmes `MI_Enemy_*` côté UE.

## Décisions prises

| Décision | Fichier de doc mis à jour |
|---|---|
| **Le Shooter fait 360 uu, pas 380** (fiche : 190 × 2). Faire diverger les hauteurs imposerait une pose de référence par mesh ou une `MeshScale` non unitaire — ce qui a cassé le ragdoll au J12. Les 10 uu de fiche sont rendus par la **largeur** : ratio 0.319 contre 0.32 visé | `SPEC_ART_DIRECTION §9.3` (encadré) — **tranché avec Louis en session** |
| Les 3 clips du Shooter sont exportés dans la foulée du mesh | **tranché avec Louis en session** ; `04_ROADMAP` J12 |
| **Tout l'ambre du Grunt est retiré**, pas seulement déplacé : `§9.3` donne au Shooter un accent « sur le canon uniquement ». Un Shooter qui garderait les anneaux du Grunt aurait deux sources de lecture concurrentes | `SPEC_ART_DIRECTION §9.5` |
| Le bras gauche est **rentré de 6 à 24 uu** (dégressif de l'épaule vers la main) alors que ses os, eux, restent écartés. Sans ça le ratio « maigre » est inatteignable : les os placent la main à `y = 62`. Assumé — c'est un décalage rigide de pièce, et le Shooter **ne court jamais** (`§9.3`, `MoveSpeed 350`) | ici, et signalé à Louis |
| `colors_type='SRGB'` à l'export, **par alignement sur le Grunt** et non par choix esthétique | `12_PIEGES §5.91` |
| Valeurs de silhouette dérivées pour `DA_Enemy_Shooter`, dont `CapsuleRadius 58` (contre 70 au Grunt) | `07_TUNING §13`, **marquées À CALIBRER** |

## Valeurs modifiées

Aucune valeur existante de `07_TUNING` touchée. **Ajout** d'un bloc « Silhouette du Shooter »
au `§13` — 6 clés dérivées d'une mesure sur le `.blend`, toutes `[À CALIBRER]`, **aucune posée
dans UE**.

## Ressenti de playtest

**Non évaluable par l'agent (R8).** Ce que la mesure prouve : le ratio, les tris, les poids, le
contact au sol, l'identité des os. Ce qu'elle ne prouve pas et que seul Louis peut trancher :
est-ce qu'on **reconnaît** un Shooter d'un Grunt en 3 frames à 3000 uu/s, et est-ce que le
télégraphe se voit assez tôt une fois le mesh en jeu.

## Bugs rencontrés

| Bug | Gravité | Corrigé ? |
|---|---|---|
| Rétrécir les pièces de pied « autour de l'axe de l'os » les met aussi à l'échelle en Z : **le personnage lévitait de 0,7 uu**. Invisible sur toute mesure globale | 🔴 | oui — `12_PIEGES §5.92` |
| `object.copy()` recopie `hide_render` : deux planches de rendu **entièrement blanches**, `render()` renvoyant `FINISHED` | 🟠 | oui — `§5.90` |
| Les vertex colors sortent en **sRGB** : le `B = 0.85` annoncé par la doc du Grunt arrive à **`0.9309`** dans le FBX, donc dans UE | 🟠 | constaté et **aligné** (le Shooter fait pareil) — `§5.91` |
| Première version du canon : masse uniforme, lue comme un **manteau** et non comme une arme. Deux itérations — segmentation (culasse / col / tube / collier / bouche), puis **allongement sous la ligne du poing** — ont été nécessaires. C'est l'allongement qui a tranché | 🟠 | oui, jugé sur rendu et pas sur chiffres |
| Les globals d'un `exec` ne survivent pas d'un appel MCP au suivant : chaque itération repartait de zéro | 🟠 | contourné — le kit vit dans le datablock `od_shooter` |

## Demain

- Retour de Louis sur la planche → corrections de silhouette **avant** l'import UE
  (retoucher un mesh déjà importé coûte un réimport manuel à 3 pièges connus).
- Puis import : `Enemies/Shooter/` pour le mesh, les 3 `AnimSequence` sur `SKEL_Enemy_Humanoid`,
  `PHYS_Enemy_Grunt` réutilisable tel quel (mêmes os).
- Puis le J13 gameplay : `BP_Enemy_Shooter` + `ST_Enemy_Shooter` + `BP_EnemyProjectile`.

---

## Checklist de validation manuelle (R8) — à faire par Louis

**Sur la planche, sans ouvrir Blender** — `Art_Source/Preview/shooter_*.png` :

- [ ] `08_vs_grunt` : est-ce que les deux se distinguent **d'un coup d'œil**, sans lire les détails ?
- [ ] `06_greyscale` : la silhouette tient-elle **sans la couleur** (test `§3.3`) ?
- [ ] `07_fire` : quand le canon est braqué sur toi, est-ce que **tu sais que ça va partir** ?
- [ ] `05_head` : la fente ambre se lit-elle comme une visière, ou comme une bouche ?
- [ ] `03_side` : de profil, côté canon, le Shooter reste-t-il identifiable ?
- [ ] Le bras gauche rentré te choque-t-il, ou passe-t-il comme un bras maigre plaqué au corps ?

**Le curseur si ça cloche** : tout est dans `od_shooter` du `.blend` — `NARROW`/`AX` pour la
maigreur, `TB`/`TG` pour le bras gauche, `cannon_pieces()` pour le canon. `build()` reconstruit
tout, il n'y a rien à défaire à la main.

## Vérifications de fin de journée

- [x] Tous les BP recompilés, zéro warning — *sans objet, aucun Blueprint touché*
- [ ] 3 minutes de jeu réel — **impossible : le mesh n'est pas importé**
- [x] Roadmap cochée — J13 « mesh du Shooter », et la dette « clips Shooter » du J12
- [x] Tuning à jour — bloc « Silhouette du Shooter » ajouté au `§13`, tout en `À CALIBRER`
- [x] Registre des pièges alimenté — `§5.90`, `§5.91`, `§5.92`
- [ ] Commit fait — **en attente de la validation de Louis (R10)**

> ⚠️ **À signaler avant tout commit** : `Content/OVERDRIVE/Core/GS_Overdrive.uasset` était déjà
> modifié et `Content/OVERDRIVE/Core/Enums/` déjà non suivi **à l'ouverture de cette session**.
> Ils ne viennent pas de ce travail — aucun asset UE n'a été touché ici. `R11` : vérifier qui est
> passé avant de les embarquer.
