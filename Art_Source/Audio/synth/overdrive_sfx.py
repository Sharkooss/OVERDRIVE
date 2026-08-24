"""
overdrive_sfx — recettes des SFX d'OVERDRIVE.

Une fonction par son du catalogue. Les descriptions sonores citees en
docstring sont celles de Docs/Specs/SPEC_AUDIO.md §2, qui fait foi (D19).

TOUS les nombres reglables sont dans le dict P ci-dessous : c'est la seule
zone a toucher pour iterer apres une ecoute. Ne modifie pas les recettes
elles-memes tant qu'un simple parametre peut faire le travail.

Usage :
    python overdrive_sfx.py              # regenere tout dans ../out/
    python overdrive_sfx.py S_Laser_Hit_Head
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from sfx_core import (SR, at, bandpass, chord, declick, env_ar, env_perc, fit,
                      gain_db, highpass, layer, loop_am, loop_spectral,
                      loop_stereo, lowpass, noise, normalize, peak_dbfs,
                      pitch_shift, resonate, ring, saw_sweep, shape_band,
                      shape_peaks, sine_sweep, soft_clip, sweep_bandpass,
                      tone, trim, widen, write_wav)

OUT = Path(__file__).resolve().parent.parent / "out"


# ==========================================================================
# PARAMETRES — la seule zone a editer entre deux ecoutes
# ==========================================================================

P = {
    # ---- S_Laser_Fire (250 ms, 2D, 4 var) --------------------------------
    # "attaque = transient claquant 3-8 kHz · corps = sweep saw descendant
    #  · queue = resonance 120 ms"
    "fire": {
        "dur":          0.250,
        "click_lo":     3000.0,   # bande du transient d'attaque
        "click_hi":     8000.0,
        "click_tau":    0.0035,   # plus court = plus claquant
        "click_amp":    0.85,
        "body_f0":      1400.0,   # depart du sweep saw
        "body_f1":      190.0,    # arrivee
        "body_dur":     0.130,
        "body_curve":   0.35,     # <1 : chute vite puis s'aplatit
        "body_tau":     0.050,
        "body_amp":     1.00,
        "body_drive":   2.6,      # saturation du corps
        "tail_hz":      520.0,    # resonance de queue
        "tail_q":       9.0,
        "tail_delay":   0.130,    # attaque + corps + queue = les 250 ms de la spec
        "tail_dur":     0.120,
        "tail_tau":     0.048,
        "tail_amp":     0.34,
        "hpf":          140.0,    # SPEC_AUDIO §7 : passe-haut sauf impacts lourds
        "width":        0.30,
    },

    # ---- S_Laser_Hit_Body (150 ms, 2D, 4 var) ----------------------------
    # "thud sourd + « fizz » electrique, bas-medium"
    "hit_body": {
        "dur":          0.150,
        "thud_f0":      110.0,
        "thud_f1":      52.0,
        "thud_dur":     0.075,
        "thud_curve":   0.40,
        "thud_tau":     0.028,
        "thud_amp":     1.00,
        "fizz_lo":      2200.0,
        "fizz_hi":      6500.0,
        "fizz_dur":     0.110,
        "fizz_tau":     0.030,
        "fizz_amp":     0.34,     # monter = plus electrique, moins charnu
        "fizz_ringmod": 85.0,     # modulation en anneau = crepitement
        "mid_lo":       260.0,    # la couche "bas-medium" du texte de spec
        "mid_hi":       900.0,
        "mid_tau":      0.040,
        "mid_amp":      0.45,
        "drive":        1.8,
        "hpf":          45.0,
        "width":        0.25,
    },

    # ---- S_Laser_Hit_Head (300 ms, 2D, 3 var) ----------------------------
    # "timbre nettement distinct : crack aigu + sub court + micro-silence avant"
    "hit_head": {
        "dur":          0.300,
        "gap":          0.022,    # LE micro-silence. C'est lui qui fait le headshot.
        "crack_lo":     4000.0,
        "crack_hi":     11000.0,
        "crack_tau":    0.006,    # tres court : c'est un crack, pas un souffle
        "crack_amp":    1.00,
        "chirp_f0":     9500.0,   # descente aigue qui double le crack
        "chirp_f1":     2200.0,
        "chirp_dur":    0.020,
        "chirp_curve":  0.45,
        "chirp_amp":    0.55,
        "sub_f0":       78.0,
        "sub_f1":       42.0,
        "sub_dur":      0.130,
        "sub_curve":    0.50,
        "sub_tau":      0.045,
        "sub_amp":      0.90,     # "sub court" : present mais il ne doit pas trainer
        "ring_hz":      (2350.0, 3900.0, 5600.0),   # queue cristalline
        "ring_tau":     (0.075, 0.050, 0.032),
        "ring_amp":     0.20,
        "drive":        1.5,
        "width":        0.45,     # plus large que le body : ca aide a le distinguer
    },

    # ---- S_Enemy_Death (500 ms, 3D mono, 4 var) --------------------------
    # "shatter cristallin descendant, queue 400 ms"
    "death": {
        "dur":          0.500,
        "shards":       16,       # nombre d'eclats
        "shard_spread": 0.190,    # etalement des eclats dans le temps
        "shard_f_hi":   5200.0,   # premier eclat
        "shard_f_lo":   900.0,    # dernier eclat — la descente
        "shard_tau":    (0.014, 0.045),
        "shard_amp":    0.55,
        "burst_lo":     700.0,    # souffle initial qui colle les eclats ensemble
        "burst_hi":     7000.0,
        "burst_tau":    0.035,
        "burst_amp":    0.45,
        "tail_delay":   0.100,    # shatter ~100 ms puis queue 400 ms = 500 ms
        "tail_dur":     0.400,
        "tail_hz":      (620.0, 1450.0, 2600.0),
        "tail_tau":     (0.175, 0.130, 0.090),
        "tail_amp":     0.22,
        "tail_air":     0.10,     # nappe de bruit filtre qui simule la reverbe
        "hpf":          160.0,
    },
    # ======================================================================
    # MOUVEMENT — SPEC_AUDIO §2.1
    # ======================================================================

    # "souffle court, attaque douce, corps bruite filtre, queue nulle"
    #
    # RESYNTHESE J14e — retour de Louis manche en main (SPEC_AUDIO §2.1,
    # encadre "Retours de playtest") : "un peu trop trop fort / sec et aigu",
    # alors que la fiche du son dit "attaque douce" et -8 dB. Trois causes
    # mesurees sur l'ancien echantillon (analyze.py) :
    #   1. centroide 2166 Hz  -> "aigu". S_Land_Light, valide, est a 780 Hz.
    #   2. attaque 0.1 ms     -> "sec". La rampe de 8 ms existait bien dans
    #      l'enveloppe, mais `trim` la MANGEAIT : elle est sous -60 dBFS de la
    #      crete, donc coupee a l'export. D'ou trim_out=False dans le CATALOG.
    #   3. crete -3.4 dBFS    -> "trop fort". Voir la cle "gain" ci-dessous.
    "jump": {
        "dur":          0.155,    # 0.120 de corps + la rampe d'attaque douce
        "f0":           980.0,    # etait 1600
        "f1":           330.0,    # etait 700
        "width":        2.4,      # etait 3.0 : bande moins soufflante
        "attack":       0.024,    # "attaque douce" : etait 0.008
        "tau":          0.042,
        "release":      0.055,    # "queue nulle" : on coupe net, mais sans clic
        "amp":          1.00,
        "hpf":          90.0,     # etait 160 : laisse passer le corps du souffle
        # dB APRES normalisation, applique par `render` (cf. `_e`).
        # SPEC_AUDIO §2.1 donne -8 dB a S_Jump et -3 dB a S_Dash, le son de
        # mouvement le plus fort. Les SCL_* n'existent pas encore (§9, S1 non
        # livre) : le seul porteur possible de cet ecart est l'echantillon.
        # -8 - (-3) = -5 dB.
        "gain":         -5.0,
    },

    # "clic mat + basse courte, pas de queue"
    "land_light": {
        "dur":          0.150,
        "click_lo":     300.0,    # "mat" : bande basse, rien au-dessus de 3 kHz
        "click_hi":     2600.0,
        "click_tau":    0.008,
        "click_amp":    1.00,
        "low_f0":       150.0,
        "low_f1":       88.0,
        "low_dur":      0.130,
        "low_curve":    0.45,
        "low_tau":      0.036,
        # "basse COURTE" : ce son doit rester plus leger que S_Land_Heavy.
        # A 0.85 il avait plus de grave que l'atterrissage lourd — a l'envers.
        "low_amp":      0.42,
        "hpf":          40.0,
        "width":        0.18,
    },

    # "impact sub 60 Hz + noise burst, queue 200 ms"
    "land_heavy": {
        "dur":          0.400,
        "sub_f0":       95.0,
        "sub_f1":       48.0,
        "sub_dur":      0.220,
        "sub_curve":    0.50,
        "sub_tau":      0.078,
        "sub_amp":      1.00,
        "burst_lo":     120.0,
        "burst_hi":     4500.0,
        "burst_tau":    0.022,
        "burst_amp":    0.70,
        "tail_delay":   0.030,
        "tail_dur":     0.380,    # recouvre l'impact et porte jusqu'aux 400 ms
        "tail_lpf":     900.0,
        "tail_tau":     0.095,    # la "queue 200 ms" audible du texte de spec
        "tail_amp":     0.28,
        "drive":        1.6,
        "hpf":          28.0,     # impact lourd : SPEC_AUDIO §7 leve le HPF a 120
        "width":        0.22,
    },

    # "whoosh synthetique, sweep descendant 4 kHz -> 400 Hz, attaque immediate"
    "dash": {
        "dur":          0.250,
        "f0":           4000.0,   # les valeurs sont litteralement dans la spec
        "f1":           400.0,
        "width":        2.8,
        "curve":        0.55,
        "attack":       0.0005,   # "attaque immediate"
        "tau":          0.075,
        "amp":          1.00,
        "res_hz":       520.0,    # petit corps a l'arrivee du sweep
        "res_q":        6.0,
        "res_amp":      0.22,
        "hpf":          120.0,
        "width_st":     0.40,
    },

    # "double bip aigu, tres court, cristallin"
    # Meme famille que S_Heat_Ready (§2.2) : sinus purs + octave, rien d'autre.
    "dash_ready": {
        "dur":          0.090,
        "bip1_hz":      2100.0,
        "bip2_hz":      3150.0,   # une quinte au-dessus : ca monte, donc c'est pret
        "bip_gap":      0.040,
        "bip_tau":      0.010,
        "bip_len":      0.045,
        "octave_amp":   0.28,     # l'harmonique qui fait "cristallin"
        "width":        0.30,
    },

    # "scratch bruite + montee de resonance"
    "slide_start": {
        "dur":          0.200,
        "f0":           600.0,    # ca MONTE : c'est une prise d'appui
        "f1":           1650.0,
        "width":        1.8,
        "curve":        1.0,
        "attack":       0.004,
        "release":      0.045,
        "rough_hz":     90.0,     # rugosite du scratch
        "rough_depth":  0.35,
        "res_hz":       1500.0,
        "res_q":        10.0,
        "res_amp":      0.30,
        "hpf":          180.0,
        "width_st":     0.30,
    },

    # "boucle de bruit filtre band-pass ~1.2 kHz, seamless"
    "slide_loop": {
        "dur":          2.000,    # assez long pour ne pas s'entendre tourner
        "lo":           700.0,    # centre geometrique = sqrt(700*2100) = 1212 Hz
        "hi":           2100.0,
        # ordre 4.5 et non 2 : a 12 dB/oct la traine aigue portait le
        # centroide a 3200 Hz, loin des "~1.2 kHz" de la spec.
        "order":        4.5,
        "tilt":         -0.20,
        "am1_cycles":   3,        # ENTIER obligatoire : sinon la boucle claque
        "am1_depth":    0.16,
        "am2_cycles":   7,
        "am2_depth":    0.10,
        "decorr":       0.50,
    },

    # "queue descendante, decay 250 ms"
    "slide_end": {
        "dur":          0.250,
        "f0":           1500.0,
        "f1":           380.0,
        "width":        2.2,
        "curve":        0.80,
        "attack":       0.002,
        "tau":          0.085,
        "hpf":          120.0,
        "width_st":     0.28,
    },

    # "claquement + resonance"
    #
    # RESYNTHESE J14e — retour de Louis : "il sonne pas bien" ; on n'entend pas
    # qu'on S'ACCROCHE. Mesure de l'ancien echantillon : centroide 2714 Hz,
    # crest 20 dB, 17 % d'energie au-dessus de 4 kHz — c'etait un claquement
    # metallique sec, et RIEN d'autre. Les 4 partiels a tau <= 45 ms mouraient
    # sous le transitoire.
    #
    # Le son ne raconte pas un impact, il raconte un CONTACT QUI DURE. Quatre
    # couches, dans l'ordre ou l'oreille les lit :
    #   clack  : le contact (court, mais plus bas et moins dominant qu'avant)
    #   body   : le poids du corps qui arrive sur le mur (260 -> 150 Hz)
    #   res    : le mur qui resonne — partiels BAS et LONGS (beton, pas metal)
    #   scuff  : LA COUCHE QUI MANQUAIT. Frottement qui MONTE apres l'impact,
    #            centre sur les memes pics que S_WallRide_Loop (980/1520 Hz) :
    #            le one-shot se resout dans le timbre de la boucle, ce qui EST
    #            la sensation d'accroche.
    "wallride_enter": {
        "dur":          0.220,    # etait 0.180 : il faut de la place pour scuff
        "clack_lo":     700.0,    # etait 1800
        "clack_hi":     4500.0,   # etait 8000
        "clack_tau":    0.006,
        "clack_amp":    0.90,     # etait 1.35 : il ne doit plus ecraser le reste
        "body_f0":      260.0,
        "body_f1":      150.0,
        "body_dur":     0.090,
        "body_curve":   0.45,
        "body_tau":     0.032,
        "body_amp":     0.85,
        # partiels inharmoniques BAS : beton/panneau, plus la ferraille de 3.4 kHz
        "res_hz":       (430.0, 640.0, 950.0, 1380.0),
        "res_tau":      (0.110, 0.085, 0.060, 0.040),
        "res_amp":      0.55,
        # frottement : bande large filee sur les pics de S_WallRide_Loop
        "scuff_delay":  0.022,
        "scuff_dur":    0.170,
        "scuff_lo":     820.0,
        "scuff_hi":     2600.0,
        "scuff_peaks":  (980.0, 1520.0),
        "scuff_q":      9.0,
        "scuff_attack": 0.045,    # il MONTE : c'est ca, "s'accrocher"
        "scuff_rel":    0.070,
        "scuff_amp":    0.50,
        "hpf":          90.0,     # etait 200 : le body doit passer
        "width":        0.35,
    },

    # "frottement metallique tonal" — lit statique ; MS_WallRide (§4.3) fera
    # monter le Q au runtime. Ce WAV ne doit donc PAS deja etre urgent.
    "wallride_loop": {
        "dur":          2.000,
        "lo":           500.0,
        "hi":           3000.0,
        "order":        4.5,      # meme raison que slide_loop
        "tilt":         -0.30,
        "peaks":        (980.0, 1520.0, 2290.0),
        "peak_q":       28.0,
        "peak_amount":  1.60,
        "am_cycles":    5,
        "am_depth":     0.14,
        "decorr":       0.45,
    },

    # "impact + whoosh, plus aigu que S_Jump"
    "walljump": {
        "dur":          0.220,
        "imp_lo":       400.0,
        "imp_hi":       3000.0,
        "imp_tau":      0.010,
        "imp_amp":      0.75,
        "low_f0":       180.0,
        "low_f1":       95.0,
        "low_dur":      0.050,
        "low_tau":      0.018,
        "low_amp":      0.50,
        "wh_f0":        5000.0,   # S_Jump part de 1600 : celui-ci est bien plus aigu
        "wh_f1":        900.0,
        "wh_width":     2.6,
        "wh_curve":     0.60,
        "wh_tau":       0.070,
        "wh_amp":       0.85,
        "hpf":          130.0,
        "width":        0.38,
    },

    # S_Wind_Loop — 2 COUCHES, pas 2 variantes (§2.1 colonne "Var.").
    # Placeholder : MS_Wind_Speed (§4.2) genere son bruit dans le moteur.
    "wind_low": {
        "dur":          3.000,
        "lo":           120.0,
        "hi":           2500.0,
        "order":        2.0,
        "tilt":         -0.50,    # pente rose
        "am1_cycles":   2,
        "am1_depth":    0.12,
        "am2_cycles":   5,
        "am2_depth":    0.08,
        "decorr":       0.90,     # "stereo large"
    },
    "wind_high": {
        "dur":          3.000,
        "lo":           3000.0,   # §4.2 : "seconde couche band-passe 3-6 kHz"
        "hi":           6000.0,
        "order":        3.0,
        "tilt":         0.0,
        "am1_cycles":   3,
        "am1_depth":    0.18,
        "am2_cycles":   0,
        "am2_depth":    0.0,
        "decorr":       1.00,
    },

    # ======================================================================
    # COMBAT / ENNEMI — le reste de §2.2 et §2.3
    # ======================================================================

    # "clic sec + petite queue metallique, distant" — 3D, donc MONO
    "impact_surface": {
        "dur":          0.180,
        "click_lo":     1800.0,
        "click_hi":     9000.0,
        "click_tau":    0.003,
        "click_amp":    1.00,
        "res_hz":       (2600.0, 4100.0, 5900.0),
        "res_tau":      (0.030, 0.022, 0.014),
        "res_amp":      0.26,
        "slap_delay":   0.012,    # micro-reflexion : c'est ce qui dit "loin"
        "slap_amp":     0.18,
        "distance_lpf": 6500.0,   # "distant" : les aigus se perdent en chemin
        "hpf":          220.0,
    },

    # "grunt court + fizz" — 3D, donc MONO
    "enemy_hit": {
        "dur":          0.180,
        "grunt_f0":     165.0,
        "grunt_f1":     128.0,
        "grunt_dur":    0.175,
        "grunt_curve":  0.60,
        "grunt_tau":    0.050,
        "grunt_attack": 0.004,
        "grunt_amp":    1.00,
        "formant_1":    620.0,    # deux formants = voyelle, donc "grunt"
        "formant_q1":   8.0,
        "formant_2":    1150.0,
        "formant_q2":   10.0,
        "fizz_lo":      2500.0,
        "fizz_hi":      6500.0,
        "fizz_dur":     0.070,
        "fizz_tau":     0.022,
        "fizz_amp":     0.30,
        "fizz_ringmod": 110.0,
        "drive":        1.7,
        "hpf":          90.0,
    },

    # "ticks courts, intervalle qui se resserre avec HeatRatio"
    # Le resserrement est un timer BP : ce WAV est UN tick.
    # Contrainte dominante : il sera joue des dizaines de fois par seconde
    # a la fin. Tout ce qui agresse ici devient insupportable en 3 secondes.
    "heat_warning": {
        "dur":          0.040,
        "tick_hz":      2650.0,
        "tick_tau":     0.007,
        "tick_amp":     1.00,
        "octave_amp":   0.22,
        "click_lo":     3000.0,
        "click_hi":     8000.0,   # plafonne : rien de strident
        "click_tau":    0.0015,
        "click_amp":    0.30,
        "hpf":          400.0,
        "width":        0.20,
    },

    # ======================================================================
    # MELEE ET IMPACT — les deux plus gros sons du jeu (§2.2)
    # ======================================================================

    # "whoosh grave, plus lourd que S_Dash"
    "melee_swing": {
        "dur":          0.200,
        "f0":           1800.0,   # S_Dash part de 4000 : celui-ci est bien plus grave
        "f1":           180.0,
        "width":        3.4,      # plus large = plus de masse
        "curve":        0.50,
        "attack":       0.0015,
        "tau":          0.058,
        "amp":          1.00,
        "low_f0":       140.0,    # corps grave que le dash n'a pas
        "low_f1":       80.0,
        "low_dur":      0.110,
        "low_tau":      0.038,
        "low_amp":      0.40,
        "hpf":          55.0,
        "width_st":     0.34,
    },

    # "le plus gros son du jeu apres le wall slam : sub 50 Hz + crunch + saturation"
    "melee_hit": {
        "dur":          0.350,
        "sub_f0":       75.0,     # §2.2 dit "sub 50 Hz" : on y arrive par le bas
        "sub_f1":       45.0,
        "sub_dur":      0.250,
        "sub_curve":    0.55,
        "sub_tau":      0.090,
        "sub_amp":      1.20,     # il domine : c'est le poids du coup
        "crunch_lo":    200.0,
        "crunch_hi":    3000.0,
        "crunch_dur":   0.120,
        "crunch_tau":   0.030,
        "crunch_amp":   0.85,
        "crunch_drive": 6.0,      # "saturation" : franche, pas discrete
        "snap_lo":      2500.0,   # transitoire qui donne le point d'impact
        "snap_hi":      9000.0,
        "snap_tau":     0.0035,
        "snap_amp":     0.55,
        "tail_dur":     0.220,
        "tail_lpf":     700.0,
        "tail_tau":     0.070,
        "tail_amp":     0.30,
        "drive":        2.2,
        "hpf":          25.0,     # impact lourd : le HPF a 120 de §7 ne s'applique pas
    },

    # "impact beton massif + shatter + queue 600 ms. Le son le PLUS FORT du jeu."
    # 3D (mono) et +1 dB : il doit ecraser S_Melee_Hit.
    "wallslam": {
        "dur":          0.700,
        "sub_f0":       70.0,
        "sub_f1":       36.0,
        "sub_dur":      0.320,
        "sub_curve":    0.55,
        "sub_tau":      0.115,
        "sub_amp":      2.80,   # doit depasser le sub de S_Melee_Hit (33 %)
        # beton = large bande MATE, surtout pas metallique
        "conc_lo":      90.0,
        "conc_hi":      2200.0,
        "conc_dur":     0.180,
        "conc_tau":     0.045,
        "conc_amp":     0.72,   # baisse : elle diluait la masse du sub
        "shards":       9,
        "shard_spread": 0.150,
        "shard_f_hi":   3800.0,
        "shard_f_lo":   700.0,
        "shard_tau":    (0.018, 0.055),
        "shard_amp":    0.38,
        "tail_delay":   0.090,
        "tail_dur":     0.600,    # la "queue 600 ms" du texte de spec
        "tail_lo":      120.0,
        "tail_hi":      2600.0,
        "tail_tau":     0.185,
        "tail_amp":     0.24,
        "drive":        1.35,   # a 2.0 le tanh ecretait le sub
        "hpf":          24.0,
    },

    # ======================================================================
    # CHALEUR — le reste de §2.2
    # ======================================================================

    # "vapeur + clunk mecanique + coupure nette (l'arme se ferme)"
    "overheat": {
        "dur":          0.600,
        "steam_lo":     1800.0,
        "steam_hi":     7500.0,
        "steam_tau":    0.230,    # la vapeur s'echappe et decroit
        "steam_amp":    0.52,
        "clunk_at":     0.300,    # le mecanisme se referme
        "clunk_lo":     150.0,
        "clunk_hi":     1400.0,
        "clunk_tau":    0.022,
        "clunk_amp":    1.00,
        "clunk_res":    (285.0, 430.0, 690.0),
        "clunk_rtau":   (0.050, 0.035, 0.022),
        "clunk_ramp":   0.80,   # "l'arme se ferme" doit s'entendre
        # LA coupure : tout s'arrete d'un coup a 0.585 s. Le silence qui suit
        # est l'information — l'arme est fermee, inutile d'insister.
        "cut_at":       0.585,
        "cut_fade":     0.008,
        "hpf":          90.0,
        "width":        0.25,
    },

    # "montee courte 2 notes, timbre cristallin (meme famille que S_Dash_Ready)"
    # Meme construction que dash_ready (ring + octave), pitches differents :
    # meme famille a l'oreille, jamais confondus.
    "heat_ready": {
        "dur":          0.250,
        "n1_hz":        1600.0,
        "n2_hz":        2400.0,   # meme quinte que dash_ready (2100 -> 3150)
        "gap":          0.075,
        "tau":          0.048,    # bien plus long que dash_ready (0.010)
        "note_len":     0.170,
        "octave_amp":   0.24,
        "width":        0.32,
    },

    # ======================================================================
    # ENNEMI — le reste de §2.3. Tous 3D, donc MONO.
    # ======================================================================

    # "grognement synthetique court, bas-medium 200-500 Hz"
    "enemy_alert": {
        "dur":          0.400,
        "f0":           210.0,    # la bande 200-500 est litteralement dans la spec
        "f1":           330.0,
        "f2":           240.0,    # monte puis retombe = un grognement
        "seg1":         0.150,
        "seg2":         0.250,
        "formant_1":    420.0,
        "formant_q1":   7.0,
        "formant_2":    880.0,
        "formant_q2":   9.0,
        "growl_hz":     34.0,     # modulation lente = rugosite vocale
        "growl_depth":  0.40,
        "attack":       0.012,
        "tau":          0.180,
        "drive":        2.4,
        "hpf":          120.0,
        "lpf":          2600.0,   # rien de brillant : ce n'est pas un cri
    },

    # "tell : charge 150 ms puis depart sec. Le tell est OBLIGATOIRE."
    "enemy_shoot": {
        "dur":          0.400,
        "tell_dur":     0.150,    # non negociable : c'est du gameplay (§2.3)
        "tell_f0":      220.0,
        "tell_f1":      900.0,    # ca monte : le joueur doit savoir que ca part
        "tell_curve":   1.6,      # tient bas puis grimpe tard = urgence
        "tell_amp":     0.72,   # c'est du gameplay (§2.3), pas du decor
        "tell_res_q":   9.0,
        "shot_lo":      1200.0,
        "shot_hi":      7000.0,
        "shot_tau":     0.008,
        "shot_amp":     1.00,
        "body_f0":      1100.0,
        "body_f1":      260.0,
        "body_dur":     0.090,
        "body_curve":   0.40,
        "body_tau":     0.035,
        "body_amp":     0.75,
        "tail_dur":     0.260,
        "tail_hz":      480.0,
        "tail_q":       8.0,
        "tail_tau":     0.090,
        "tail_amp":     0.22,
        "drive":        2.0,
        "hpf":          130.0,
    },

    # "bourdonnement grave, doppler active" — boucle MONO (3D + doppler)
    "projectile_loop": {
        "dur":          1.500,
        "lo":           80.0,
        "hi":           520.0,
        "order":        3.5,
        "tilt":         -0.30,
        "peaks":        (110.0, 165.0, 248.0),   # harmoniques = bourdonnement tonal
        "peak_q":       26.0,
        "peak_amount":  2.20,
        "am_cycles":    6,
        "am_depth":     0.22,
    },

    # "whoosh bref panoramique, INFO CRITIQUE" — doit percer le mix
    "projectile_whizz": {
        "dur":          0.250,
        "f0":           5200.0,   # passage rapide : aigu vers grave, facon doppler
        "f1":           900.0,
        "width":        2.0,      # bande etroite = siffle, ca percute mieux
        "curve":        0.75,
        "attack":       0.004,
        "peak_at":      0.35,     # le maximum est au MILIEU : c'est un passage
        "release":      0.120,
        "amp":          1.00,
        "hpf":          400.0,
    },

    # "impact sub + metal, DOIT S'ENTENDRE A 40 M (avertissement)"
    # A 40 m l'attenuation a mange le sub : c'est la couche METAL qui porte
    # l'information. Elle doit donc etre forte, pas decorative.
    "tank_step": {
        "dur":          0.400,
        "sub_f0":       58.0,
        "sub_f1":       32.0,
        "sub_dur":      0.260,
        "sub_curve":    0.55,
        "sub_tau":      0.090,
        "sub_amp":      1.10,
        "metal_hz":     (390.0, 610.0, 940.0, 1480.0),
        "metal_tau":    (0.090, 0.070, 0.050, 0.030),
        "metal_amp":    0.60,     # volontairement haut : c'est ce qui porte loin
        "burst_lo":     200.0,
        "burst_hi":     3200.0,
        "burst_tau":    0.020,
        "burst_amp":    0.55,
        "drive":        1.8,
        "hpf":          26.0,
    },

    # ======================================================================
    # JOUEUR — §2.3
    # ======================================================================

    # "impact + inspiration coupee + filtrage instantane du vent"
    # NB : le filtrage du vent est le parametre runtime HurtDuck de
    # MS_Wind_Speed (§4.2 / §5). Il n'est PAS dans ce WAV et ne peut pas l'etre.
    "player_hurt": {
        "dur":          0.500,
        "imp_f0":       120.0,
        "imp_f1":       58.0,
        "imp_dur":      0.130,
        "imp_curve":    0.45,
        "imp_tau":      0.045,
        "imp_amp":      1.00,
        "thwack_lo":    300.0,
        "thwack_hi":    3400.0,
        "thwack_tau":   0.018,
        "thwack_amp":   0.70,
        # "inspiration coupee" : un souffle qui MONTE puis s'arrete net.
        # C'est l'arret brutal qui fait l'effet, pas le souffle.
        "gasp_at":      0.055,
        "gasp_dur":     0.175,
        "gasp_lo":      700.0,
        "gasp_hi":      2300.0,
        "gasp_amp":     0.42,
        "gasp_cut":     0.010,    # coupure du souffle, tres courte
        "tail_dur":     0.440,
        "tail_lpf":     600.0,
        "tail_tau":     0.130,
        "tail_amp":     0.22,
        "drive":        1.9,
        "hpf":          40.0,
        "width":        0.28,
    },

    # "coupure seche + descente de pitch generale"
    # Tout le jeu ralentit et s'eteint : un seul geste, pas un empilement.
    "player_death": {
        "dur":          0.900,
        "cut_lo":       200.0,    # la coupure seche, au tout debut
        "cut_hi":       5000.0,
        "cut_tau":      0.012,
        "cut_amp":      1.00,
        "fall_f0":      420.0,    # la descente generale
        "fall_f1":      52.0,
        "fall_dur":     0.860,
        "fall_curve":   1.25,     # tient puis s'effondre
        "fall_tau":     0.420,
        "fall_amp":     0.85,
        "noise_f0":     3200.0,   # une couche bruitee qui descend avec
        "noise_f1":     260.0,
        "noise_width":  2.6,
        "noise_tau":    0.300,
        "noise_amp":    0.40,
        "drive":        1.7,
        "hpf":          32.0,
        "width":        0.30,
    },

    # ======================================================================
    # UI / SYSTEME — §2.4. Synthwave SOLAIRE : majeur et brillant (§6.1),
    # sauf le rank D dont la spec demande explicitement une couleur morne.
    # ======================================================================

    # "double note claire et cristalline, discret mais net"
    "checkpoint": {
        "dur":          0.400,
        "n1":           79.0,     # Sol5
        "n2":           84.0,     # Do6 — ca monte, donc c'est acquis
        "gap":          0.110,
        "tau":          0.130,
        "note_len":     0.290,
        "partials":     (1.0, 0.28, 0.16, 0.08, 0.04),
        "bright":       0.22,   # a 0.80 puis 0.50 les partiels mouraient trop vite
        "width":        0.34,
    },

    # "stinger ascendant, enchaine sur le rank"
    # Il finit donc NON RESOLU (sur la dominante) : le stinger de rank
    # apporte la resolution. Un stinger qui conclut ici volerait sa place.
    "level_complete": {
        "dur":          1.500,
        "arp":          (60.0, 64.0, 67.0, 72.0, 76.0),
        "arp_step":     0.085,
        "arp_tau":      0.260,
        "hold":         (62.0, 67.0, 71.0),  # Sol majeur = dominante, en suspens
        "hold_at":      0.430,
        "hold_tau":     0.620,
        "hold_amp":     0.75,
        "bright":       0.42,
        "sub":          43.0,
        "sub_amp":      0.35,
        "width":        0.40,
    },

    # Les 5 stingers de rank. "D = descente morne · C/B = accord neutre puis
    # majeur · A = fanfare · S = stinger complet, le plus gratifiant du jeu."
    "rank_D": {
        "dur":          0.800,
        "notes":        (67.0, 63.0, 58.0),  # descente, tierces mineures
        "step":         0.150,
        "tau":          0.190,
        "bright":       0.95,     # harmoniques qui meurent vite = terne
        "partials":     (1.0, 0.22, 0.06),
        "lpf":          1800.0,   # etouffe
        "amp":          0.85,
        "width":        0.22,
    },
    "rank_C": {
        "dur":          1.000,
        "chord":        (60.0, 65.0, 67.0),  # Do sus4 : ni majeur ni mineur
        "spread":       0.028,
        "tau":          0.380,
        "bright":       0.60,
        "sub":          0.0,
        "width":        0.30,
    },
    "rank_B": {
        "dur":          1.300,
        "chord":        (60.0, 64.0, 67.0, 72.0),   # Do majeur : la tierce arrive
        "spread":       0.024,
        "tau":          0.520,
        "bright":       0.48,
        "sub":          36.0,
        "width":        0.34,
    },
    "rank_A": {
        "dur":          1.800,
        "arp":          (60.0, 64.0, 67.0, 72.0),
        "arp_step":     0.070,
        "arp_tau":      0.230,
        "chord":        (64.0, 67.0, 72.0, 76.0),
        "chord_at":     0.290,
        "chord_tau":    0.780,
        "spread":       0.020,
        "bright":       0.20,     # harmoniques qui tiennent = cuivre, fanfare
        "partials":     (1.0, 0.62, 0.42, 0.30, 0.20, 0.13, 0.08, 0.05),
        "sub":          40.0,
        "sub_amp":      0.40,
        "shimmer":      0.0,
        "width":        0.42,
    },
    "rank_S": {
        "dur":          2.500,
        "arp":          (60.0, 64.0, 67.0, 72.0, 76.0, 79.0),
        "arp_step":     0.062,
        "arp_tau":      0.260,
        "chord":        (64.0, 67.0, 72.0, 76.0, 79.0, 84.0),  # + la neuvieme
        "chord_at":     0.380,
        "chord_tau":    1.150,
        "spread":       0.018,
        "bright":       0.26,
        "partials":     (1.0, 0.62, 0.42, 0.30, 0.20, 0.13, 0.08, 0.05),
        "sub":          40.0,
        "sub_amp":      0.55,
        "shimmer":      0.20,     # nappe aigue qui traine : le luxe du rank S
        "width":        0.50,
    },

    # ======================================================================
    # BOSS — §2.5
    # ======================================================================
    # "1 timbre distinct par pattern". `AttackPatterns` est un tableau de Name
    # data-driven (SPEC_BOSS §39/§45) : la spec ne fixe pas leur nombre.
    # Trois timbres franchement differents, a etendre quand le boss existera.
    "boss_tell": {
        "dur":          0.550,
        "hpf":          70.0,
        # 01 — montee tonale : quelque chose se charge
        "a_f0":         130.0,
        "a_f1":         520.0,
        "a_curve":      1.7,
        "a_q":          11.0,
        # 02 — trois pulsations : quelque chose compte
        "b_hz":         220.0,
        "b_pulses":     3,
        "b_step":       0.130,
        "b_tau":        0.045,
        # 03 — grondement descendant : quelque chose arrive
        "c_f0":         340.0,
        "c_f1":         70.0,
        "c_curve":      0.70,
        "c_growl":      27.0,
        "c_depth":      0.45,
        "drive":        2.3,
    },
}

# Variantes : (demi-tons, dB). L'index 0 est la version de reference.
# SPEC_AUDIO §7 : "3-4 variantes (pitch +-2 demi-tons, gain +-2 dB)".
VARIANTS_1 = [(0.0, 0.0)]
VARIANTS_2 = [(0.0, 0.0), (+1.5, -1.0)]
VARIANTS_4 = [(0.0, 0.0), (+1.4, -1.2), (-1.7, +1.0), (+2.0, +1.8)]
VARIANTS_3 = [(0.0, 0.0), (+1.3, -1.0), (-1.5, +1.2)]
VARIANTS_5 = [(0.0, 0.0), (+1.2, -0.9), (-1.4, +0.8), (+2.0, +1.5), (-2.0, -0.6)]


# ==========================================================================
# RECETTES
# ==========================================================================

def s_laser_fire(rng: np.random.Generator) -> np.ndarray:
    """S_Laser_Fire — SPEC_AUDIO §2.2, 250 ms, 2D, -2 dB."""
    p = P["fire"]

    click = (bandpass(noise(0.020, rng), p["click_lo"], p["click_hi"])
             * env_perc(0.020, 0.0002, p["click_tau"]) * p["click_amp"])

    body = saw_sweep(p["body_f0"], p["body_f1"], p["body_dur"], p["body_curve"])
    body = soft_clip(body * env_perc(p["body_dur"], 0.0008, p["body_tau"]),
                     p["body_drive"]) * p["body_amp"]

    tail = (resonate(noise(p["tail_dur"], rng), p["tail_hz"], p["tail_q"])
            * env_perc(p["tail_dur"], 0.004, p["tail_tau"]) * p["tail_amp"])

    mix = layer(click, body, at(p["tail_delay"], tail))
    mix = highpass(fit(mix, p["dur"]), p["hpf"])
    return widen(declick(mix), rng, p["width"])


def s_laser_hit_body(rng: np.random.Generator) -> np.ndarray:
    """S_Laser_Hit_Body — SPEC_AUDIO §2.2, 150 ms, 2D, -6 dB."""
    p = P["hit_body"]

    thud = (sine_sweep(p["thud_f0"], p["thud_f1"], p["thud_dur"], p["thud_curve"])
            * env_perc(p["thud_dur"], 0.0010, p["thud_tau"]) * p["thud_amp"])

    fz = bandpass(noise(p["fizz_dur"], rng), p["fizz_lo"], p["fizz_hi"])
    ringmod = 0.55 + 0.45 * np.sin(2 * np.pi * p["fizz_ringmod"]
                                   * np.arange(len(fz)) / SR)
    fizz = fz * ringmod * env_perc(p["fizz_dur"], 0.0008, p["fizz_tau"]) * p["fizz_amp"]

    mid = (bandpass(noise(p["dur"], rng), p["mid_lo"], p["mid_hi"])
           * env_perc(p["dur"], 0.0010, p["mid_tau"]) * p["mid_amp"])

    mix = soft_clip(layer(thud, fizz, mid), p["drive"])
    mix = highpass(fit(mix, p["dur"]), p["hpf"])
    return widen(declick(mix), rng, p["width"])


def s_laser_hit_head(rng: np.random.Generator) -> np.ndarray:
    """S_Laser_Hit_Head — SPEC_AUDIO §2.2, 300 ms, 2D, 0 dB. Headshot."""
    p = P["hit_head"]

    crack = (bandpass(noise(0.030, rng), p["crack_lo"], p["crack_hi"])
             * env_perc(0.030, 0.0001, p["crack_tau"]) * p["crack_amp"])

    chirp = (sine_sweep(p["chirp_f0"], p["chirp_f1"], p["chirp_dur"], p["chirp_curve"])
             * env_perc(p["chirp_dur"], 0.0001, p["chirp_dur"] * 0.4) * p["chirp_amp"])

    sub = (sine_sweep(p["sub_f0"], p["sub_f1"], p["sub_dur"], p["sub_curve"])
           * env_perc(p["sub_dur"], 0.0015, p["sub_tau"]) * p["sub_amp"])

    tail_len = p["dur"] - p["gap"]
    tail = layer(*[ring(hz, tail_len, tau)
                   for hz, tau in zip(p["ring_hz"], p["ring_tau"])]) * p["ring_amp"]

    hit = soft_clip(layer(crack, chirp, sub, tail), p["drive"])
    # Le micro-silence est du vrai silence en tete du fichier : il ne survit
    # pas au trim. C'est voulu — le trim n'est pas applique a ce son.
    mix = fit(at(p["gap"], hit), p["dur"])
    return widen(declick(mix), rng, p["width"])


def s_enemy_death(rng: np.random.Generator) -> np.ndarray:
    """S_Enemy_Death — SPEC_AUDIO §2.3, 500 ms, 3D mono, -5 dB."""
    p = P["death"]

    burst = (bandpass(noise(0.060, rng), p["burst_lo"], p["burst_hi"])
             * env_perc(0.060, 0.0003, p["burst_tau"]) * p["burst_amp"])

    shards = []
    for i in range(p["shards"]):
        k = i / max(p["shards"] - 1, 1)
        # la descente : chaque eclat est plus grave que le precedent
        freq = p["shard_f_hi"] * (p["shard_f_lo"] / p["shard_f_hi"]) ** k
        freq *= rng.uniform(0.92, 1.09)
        tau = rng.uniform(*p["shard_tau"])
        when = k * p["shard_spread"] * rng.uniform(0.7, 1.25)
        amp = p["shard_amp"] * rng.uniform(0.45, 1.0) * (1.0 - 0.45 * k)
        shards.append(at(when, ring(freq, tau * 6, tau) * amp))

    air = (lowpass(highpass(noise(p["tail_dur"], rng), 400.0), 4200.0)
           * env_perc(p["tail_dur"], 0.010, p["tail_dur"] * 0.34) * p["tail_air"])
    partials = layer(*[ring(hz, p["tail_dur"], tau)
                       for hz, tau in zip(p["tail_hz"], p["tail_tau"])]) * p["tail_amp"]

    mix = layer(burst, *shards, at(p["tail_delay"], layer(air, partials)))
    mix = highpass(fit(mix, p["dur"]), p["hpf"])
    return declick(mix)          # mono : son 3D


# --------------------------------------------------------------------------
# Mouvement — SPEC_AUDIO §2.1
# --------------------------------------------------------------------------

def s_jump(rng: np.random.Generator) -> np.ndarray:
    """S_Jump — 155 ms, 2D, -8 dB. "souffle court, attaque douce, queue nulle"."""
    p = P["jump"]
    body = sweep_bandpass(noise(p["dur"], rng), p["f0"], p["f1"], p["width"], 0.6)
    env = env_perc(p["dur"], p["attack"], p["tau"]) * env_ar(p["dur"], 0.0, p["release"])
    mix = highpass(body * env * p["amp"], p["hpf"])
    # declick sans fade-in : la rampe de 24 ms d'env_perc EST l'attaque douce,
    # un fade supplementaire ne ferait que la dupliquer.
    return widen(declick(fit(mix, p["dur"]), 0.0), rng, 0.22)


def s_land_light(rng: np.random.Generator) -> np.ndarray:
    """S_Land_Light — 150 ms, 2D, -10 dB. "clic mat + basse courte, pas de queue"."""
    p = P["land_light"]
    click = (bandpass(noise(0.030, rng), p["click_lo"], p["click_hi"])
             * env_perc(0.030, 0.0003, p["click_tau"]) * p["click_amp"])
    low = (sine_sweep(p["low_f0"], p["low_f1"], p["low_dur"], p["low_curve"])
           * env_perc(p["low_dur"], 0.0012, p["low_tau"]) * p["low_amp"])
    mix = highpass(fit(layer(click, low), p["dur"]), p["hpf"])
    return widen(declick(mix), rng, p["width"])


def s_land_heavy(rng: np.random.Generator) -> np.ndarray:
    """S_Land_Heavy — 400 ms, 2D, -4 dB. "sub 60 Hz + noise burst, queue 200 ms"."""
    p = P["land_heavy"]
    sub = (sine_sweep(p["sub_f0"], p["sub_f1"], p["sub_dur"], p["sub_curve"])
           * env_perc(p["sub_dur"], 0.0020, p["sub_tau"]) * p["sub_amp"])
    burst = (bandpass(noise(0.090, rng), p["burst_lo"], p["burst_hi"])
             * env_perc(0.090, 0.0004, p["burst_tau"]) * p["burst_amp"])
    tail = (lowpass(noise(p["tail_dur"], rng), p["tail_lpf"])
            * env_perc(p["tail_dur"], 0.006, p["tail_tau"]) * p["tail_amp"])
    mix = soft_clip(layer(sub, burst, at(p["tail_delay"], tail)), p["drive"])
    mix = highpass(fit(mix, p["dur"]), p["hpf"])
    return widen(declick(mix), rng, p["width"])


def s_dash(rng: np.random.Generator) -> np.ndarray:
    """S_Dash — 250 ms, 2D, -3 dB. Sweep 4 kHz -> 400 Hz, attaque immediate."""
    p = P["dash"]
    src = noise(p["dur"], rng)
    wh = sweep_bandpass(src, p["f0"], p["f1"], p["width"], p["curve"])
    wh = wh * env_perc(p["dur"], p["attack"], p["tau"]) * p["amp"]
    res = (resonate(src, p["res_hz"], p["res_q"])
           * env_perc(p["dur"], 0.020, p["tau"] * 1.3) * p["res_amp"])
    mix = highpass(fit(layer(wh, res), p["dur"]), p["hpf"])
    return widen(declick(mix), rng, p["width_st"])


def s_dash_ready(rng: np.random.Generator) -> np.ndarray:
    """S_Dash_Ready — 90 ms, 2D, -14 dB. Double bip cristallin."""
    p = P["dash_ready"]

    def bip(hz: float) -> np.ndarray:
        return (ring(hz, p["bip_len"], p["bip_tau"])
                + ring(hz * 2, p["bip_len"], p["bip_tau"] * 0.55) * p["octave_amp"])

    mix = fit(layer(bip(p["bip1_hz"]), at(p["bip_gap"], bip(p["bip2_hz"]))), p["dur"])
    return widen(declick(mix), rng, p["width"])


def s_slide_start(rng: np.random.Generator) -> np.ndarray:
    """S_Slide_Start — 200 ms, 2D, -6 dB. "scratch bruite + montee de resonance"."""
    p = P["slide_start"]
    src = noise(p["dur"], rng)
    rough = 1.0 - p["rough_depth"] * (0.5 + 0.5 * np.sin(
        2 * np.pi * p["rough_hz"] * np.arange(len(src)) / SR))
    swept = sweep_bandpass(src * rough, p["f0"], p["f1"], p["width"], p["curve"])
    res = resonate(src, p["res_hz"], p["res_q"]) * p["res_amp"]
    env = env_ar(p["dur"], p["attack"], p["release"])
    mix = highpass(fit((swept + res * np.linspace(0, 1, len(src))) * env, p["dur"]),
                   p["hpf"])
    return widen(declick(mix), rng, p["width_st"])


def s_slide_loop(rng: np.random.Generator) -> np.ndarray:
    """S_Slide_Loop — boucle seamless, 2D, -9 dB. Band-pass ~1.2 kHz."""
    p = P["slide_loop"]
    x = loop_stereo(p["dur"], rng,
                    shape_band(p["lo"], p["hi"], p["order"], p["tilt"]),
                    p["decorr"])
    x = loop_am(x, p["am1_cycles"], p["am1_depth"])
    return loop_am(x, p["am2_cycles"], p["am2_depth"], phase=1.7)


def s_slide_end(rng: np.random.Generator) -> np.ndarray:
    """S_Slide_End — 250 ms, 2D, -10 dB. "queue descendante"."""
    p = P["slide_end"]
    swept = sweep_bandpass(noise(p["dur"], rng), p["f0"], p["f1"],
                           p["width"], p["curve"])
    mix = swept * env_perc(p["dur"], p["attack"], p["tau"])
    mix = highpass(fit(mix, p["dur"]), p["hpf"])
    return widen(declick(mix), rng, p["width_st"])


def s_wallride_enter(rng: np.random.Generator) -> np.ndarray:
    """S_WallRide_Enter — 220 ms, 2D, -6 dB. "claquement + resonance".

    Le son doit dire "je suis colle au mur", pas "j'ai tape dans un mur" :
    c'est le `scuff` qui monte apres l'impact qui porte cette information,
    et il est accorde sur les pics de S_WallRide_Loop pour que le one-shot
    se fonde dans la boucle qui demarre au meme instant.
    """
    p = P["wallride_enter"]
    clack = (bandpass(noise(0.025, rng), p["clack_lo"], p["clack_hi"])
             * env_perc(0.025, 0.0002, p["clack_tau"]) * p["clack_amp"])
    body = (sine_sweep(p["body_f0"], p["body_f1"], p["body_dur"], p["body_curve"])
            * env_perc(p["body_dur"], 0.0015, p["body_tau"]) * p["body_amp"])
    res = layer(*[ring(hz, p["dur"], tau)
                  for hz, tau in zip(p["res_hz"], p["res_tau"])]) * p["res_amp"]

    raw = bandpass(noise(p["scuff_dur"], rng), p["scuff_lo"], p["scuff_hi"])
    for hz in p["scuff_peaks"]:
        raw = raw + resonate(raw, hz, p["scuff_q"]) * 0.6
    scuff = (raw * env_ar(p["scuff_dur"], p["scuff_attack"], p["scuff_rel"])
             * p["scuff_amp"] / (1.0 + len(p["scuff_peaks"]) * 0.6))

    mix = layer(clack, body, res, at(p["scuff_delay"], scuff))
    mix = highpass(fit(mix, p["dur"]), p["hpf"])
    return widen(declick(mix), rng, p["width"])


def s_wallride_loop(rng: np.random.Generator) -> np.ndarray:
    """S_WallRide_Loop — boucle seamless, 2D, -7 dB. "frottement metallique tonal"."""
    p = P["wallride_loop"]
    shape = shape_peaks(shape_band(p["lo"], p["hi"], p["order"], p["tilt"]),
                        p["peaks"], p["peak_q"], p["peak_amount"])
    x = loop_stereo(p["dur"], rng, shape, p["decorr"])
    return loop_am(x, p["am_cycles"], p["am_depth"])


def s_walljump(rng: np.random.Generator) -> np.ndarray:
    """S_WallJump — 220 ms, 2D, -4 dB. "impact + whoosh, plus aigu que S_Jump"."""
    p = P["walljump"]
    imp = (bandpass(noise(0.040, rng), p["imp_lo"], p["imp_hi"])
           * env_perc(0.040, 0.0003, p["imp_tau"]) * p["imp_amp"])
    low = (sine_sweep(p["low_f0"], p["low_f1"], p["low_dur"], 0.5)
           * env_perc(p["low_dur"], 0.0010, p["low_tau"]) * p["low_amp"])
    wh = (sweep_bandpass(noise(p["dur"], rng), p["wh_f0"], p["wh_f1"],
                         p["wh_width"], p["wh_curve"])
          * env_perc(p["dur"], 0.0008, p["wh_tau"]) * p["wh_amp"])
    mix = highpass(fit(layer(imp, low, wh), p["dur"]), p["hpf"])
    return widen(declick(mix), rng, p["width"])


def _wind(key: str, rng: np.random.Generator) -> np.ndarray:
    p = P[key]
    x = loop_stereo(p["dur"], rng,
                    shape_band(p["lo"], p["hi"], p["order"], p["tilt"]),
                    p["decorr"])
    x = loop_am(x, p["am1_cycles"], p["am1_depth"])
    if p["am2_cycles"]:
        x = loop_am(x, p["am2_cycles"], p["am2_depth"], phase=2.1)
    return x


def s_wind_low(rng: np.random.Generator) -> np.ndarray:
    """S_Wind_Loop couche 1 — lit rose. Placeholder de MS_Wind_Speed (§4.2)."""
    return _wind("wind_low", rng)


def s_wind_high(rng: np.random.Generator) -> np.ndarray:
    """S_Wind_Loop couche 2 — band-passe 3-6 kHz, s'ajoute a haute vitesse."""
    return _wind("wind_high", rng)


# --------------------------------------------------------------------------
# Combat / Ennemi — le reste de §2.2 et §2.3
# --------------------------------------------------------------------------

def s_laser_impact_surface(rng: np.random.Generator) -> np.ndarray:
    """S_Laser_Impact_Surface — 180 ms, 3D mono, -12 dB. "clic sec, distant"."""
    p = P["impact_surface"]
    click = (bandpass(noise(0.020, rng), p["click_lo"], p["click_hi"])
             * env_perc(0.020, 0.0001, p["click_tau"]) * p["click_amp"])
    res = layer(*[ring(hz, p["dur"], tau)
                  for hz, tau in zip(p["res_hz"], p["res_tau"])]) * p["res_amp"]
    dry = layer(click, res)
    mix = layer(dry, at(p["slap_delay"], dry * p["slap_amp"]))
    mix = highpass(lowpass(fit(mix, p["dur"]), p["distance_lpf"]), p["hpf"])
    return declick(mix)          # mono : son 3D


def s_enemy_hit(rng: np.random.Generator) -> np.ndarray:
    """S_Enemy_Hit — 180 ms, 3D mono, -9 dB. "grunt court + fizz"."""
    p = P["enemy_hit"]
    src = saw_sweep(p["grunt_f0"], p["grunt_f1"], p["grunt_dur"], p["grunt_curve"])
    voiced = (resonate(src, p["formant_1"], p["formant_q1"])
              + resonate(src, p["formant_2"], p["formant_q2"]) * 0.7)
    grunt = (voiced * env_perc(p["grunt_dur"], p["grunt_attack"], p["grunt_tau"])
             * p["grunt_amp"])

    fz = bandpass(noise(p["fizz_dur"], rng), p["fizz_lo"], p["fizz_hi"])
    ringmod = 0.55 + 0.45 * np.sin(2 * np.pi * p["fizz_ringmod"]
                                   * np.arange(len(fz)) / SR)
    fizz = fz * ringmod * env_perc(p["fizz_dur"], 0.0008, p["fizz_tau"]) * p["fizz_amp"]

    mix = soft_clip(layer(grunt, fizz), p["drive"])
    return declick(highpass(fit(mix, p["dur"]), p["hpf"]))


def s_heat_warning(rng: np.random.Generator) -> np.ndarray:
    """S_Heat_Warning — 40 ms, 2D, -9 dB. Un tick ; le rythme est un timer BP."""
    p = P["heat_warning"]
    tick = (ring(p["tick_hz"], p["dur"], p["tick_tau"])
            + ring(p["tick_hz"] * 2, p["dur"], p["tick_tau"] * 0.5) * p["octave_amp"])
    click = (bandpass(noise(p["dur"], rng), p["click_lo"], p["click_hi"])
             * env_perc(p["dur"], 0.0001, p["click_tau"]) * p["click_amp"])
    mix = highpass(fit(layer(tick * p["tick_amp"], click), p["dur"]), p["hpf"])
    return widen(declick(mix, fade_out=0.004), rng, p["width"])


# --------------------------------------------------------------------------
# Melee et impact — les deux plus gros sons du jeu (§2.2)
# --------------------------------------------------------------------------

def s_melee_swing(rng: np.random.Generator) -> np.ndarray:
    """S_Melee_Swing — 200 ms, 2D, -7 dB. "whoosh grave, plus lourd que S_Dash"."""
    p = P["melee_swing"]
    wh = (sweep_bandpass(noise(p["dur"], rng), p["f0"], p["f1"], p["width"], p["curve"])
          * env_perc(p["dur"], p["attack"], p["tau"]) * p["amp"])
    low = (sine_sweep(p["low_f0"], p["low_f1"], p["low_dur"], 0.5)
           * env_perc(p["low_dur"], 0.004, p["low_tau"]) * p["low_amp"])
    mix = highpass(fit(layer(wh, low), p["dur"]), p["hpf"])
    return widen(declick(mix), rng, p["width_st"])


def s_melee_hit(rng: np.random.Generator) -> np.ndarray:
    """S_Melee_Hit — 350 ms, 2D, 0 dB. Sub 50 Hz + crunch + saturation."""
    p = P["melee_hit"]
    sub = (sine_sweep(p["sub_f0"], p["sub_f1"], p["sub_dur"], p["sub_curve"])
           * env_perc(p["sub_dur"], 0.0015, p["sub_tau"]) * p["sub_amp"])
    crunch = soft_clip(
        bandpass(noise(p["crunch_dur"], rng), p["crunch_lo"], p["crunch_hi"])
        * env_perc(p["crunch_dur"], 0.0005, p["crunch_tau"]),
        p["crunch_drive"]) * p["crunch_amp"]
    snap = (bandpass(noise(0.020, rng), p["snap_lo"], p["snap_hi"])
            * env_perc(0.020, 0.0001, p["snap_tau"]) * p["snap_amp"])
    tail = (lowpass(noise(p["tail_dur"], rng), p["tail_lpf"])
            * env_perc(p["tail_dur"], 0.008, p["tail_tau"]) * p["tail_amp"])
    mix = soft_clip(layer(sub, crunch, snap, at(0.030, tail)), p["drive"])
    return widen(declick(highpass(fit(mix, p["dur"]), p["hpf"])), rng, 0.26)


def s_wallslam(rng: np.random.Generator) -> np.ndarray:
    """S_WallSlam — 700 ms, 3D mono, +1 dB. Le son le plus fort du jeu."""
    p = P["wallslam"]
    sub = (sine_sweep(p["sub_f0"], p["sub_f1"], p["sub_dur"], p["sub_curve"])
           * env_perc(p["sub_dur"], 0.0015, p["sub_tau"]) * p["sub_amp"])
    conc = (bandpass(noise(p["conc_dur"], rng), p["conc_lo"], p["conc_hi"])
            * env_perc(p["conc_dur"], 0.0004, p["conc_tau"]) * p["conc_amp"])

    shards = []
    for i in range(p["shards"]):
        k = i / max(p["shards"] - 1, 1)
        freq = p["shard_f_hi"] * (p["shard_f_lo"] / p["shard_f_hi"]) ** k
        freq *= rng.uniform(0.90, 1.11)
        tau = rng.uniform(*p["shard_tau"])
        when = k * p["shard_spread"] * rng.uniform(0.6, 1.3)
        shards.append(at(when, ring(freq, tau * 6, tau)
                         * p["shard_amp"] * rng.uniform(0.5, 1.0)))

    tail = (bandpass(noise(p["tail_dur"], rng), p["tail_lo"], p["tail_hi"])
            * env_perc(p["tail_dur"], 0.015, p["tail_tau"]) * p["tail_amp"])
    mix = soft_clip(layer(sub, conc, *shards, at(p["tail_delay"], tail)), p["drive"])
    return declick(highpass(fit(mix, p["dur"]), p["hpf"]))      # mono : 3D


# --------------------------------------------------------------------------
# Chaleur — le reste de §2.2
# --------------------------------------------------------------------------

def s_overheat(rng: np.random.Generator) -> np.ndarray:
    """S_Overheat — 600 ms, 2D, -2 dB. Vapeur + clunk + coupure nette."""
    p = P["overheat"]
    steam = (bandpass(noise(p["dur"], rng), p["steam_lo"], p["steam_hi"])
             * env_perc(p["dur"], 0.006, p["steam_tau"]) * p["steam_amp"])
    thud = (bandpass(noise(0.060, rng), p["clunk_lo"], p["clunk_hi"])
            * env_perc(0.060, 0.0004, p["clunk_tau"]) * p["clunk_amp"])
    metal = layer(*[ring(hz, 0.120, tau)
                    for hz, tau in zip(p["clunk_res"], p["clunk_rtau"])]) * p["clunk_ramp"]
    mix = layer(steam, at(p["clunk_at"], layer(thud, metal)))

    # La coupure : porte franche, puis plus rien. C'est le silence qui dit
    # "l'arme est fermee" — surtout ne rien ajouter apres.
    mix = fit(mix, p["dur"])
    gate = np.ones(len(mix))
    ncut, nfade = int(p["cut_at"] * SR), max(int(p["cut_fade"] * SR), 1)
    gate[ncut:ncut + nfade] = np.linspace(1.0, 0.0, min(nfade, len(gate) - ncut))
    gate[ncut + nfade:] = 0.0

    return widen(highpass(mix * gate, p["hpf"]), rng, p["width"])


def s_heat_ready(rng: np.random.Generator) -> np.ndarray:
    """S_Heat_Ready — 250 ms, 2D, -8 dB. Meme famille que S_Dash_Ready."""
    p = P["heat_ready"]

    def note(hz: float) -> np.ndarray:
        return (ring(hz, p["note_len"], p["tau"])
                + ring(hz * 2, p["note_len"], p["tau"] * 0.5) * p["octave_amp"])

    mix = fit(layer(note(p["n1_hz"]), at(p["gap"], note(p["n2_hz"]))), p["dur"])
    return widen(declick(mix), rng, p["width"])


# --------------------------------------------------------------------------
# Ennemi — le reste de §2.3. Tous 3D, donc mono.
# --------------------------------------------------------------------------

def s_enemy_alert(rng: np.random.Generator) -> np.ndarray:
    """S_Enemy_Alert — 400 ms, 3D mono, -8 dB. Grognement 200-500 Hz."""
    p = P["enemy_alert"]
    up = saw_sweep(p["f0"], p["f1"], p["seg1"], 1.0)
    down = saw_sweep(p["f1"], p["f2"], p["seg2"], 1.0)
    src = np.concatenate([up, down])

    growl = 1.0 - p["growl_depth"] * (0.5 + 0.5 * np.sin(
        2 * np.pi * p["growl_hz"] * np.arange(len(src)) / SR))
    voiced = (resonate(src * growl, p["formant_1"], p["formant_q1"])
              + resonate(src * growl, p["formant_2"], p["formant_q2"]) * 0.65)

    mix = soft_clip(voiced * env_perc(len(src) / SR, p["attack"], p["tau"]), p["drive"])
    mix = lowpass(highpass(fit(mix, p["dur"]), p["hpf"]), p["lpf"])
    return declick(mix)


def s_enemy_shoot(rng: np.random.Generator) -> np.ndarray:
    """S_Enemy_Shoot — 400 ms, 3D mono, -5 dB. Tell 150 ms PUIS depart sec."""
    p = P["enemy_shoot"]
    # Le tell : il precede le tir de 150 ms et c'est du gameplay, pas du decor.
    tell = (resonate(saw_sweep(p["tell_f0"], p["tell_f1"], p["tell_dur"], p["tell_curve"]),
                     p["tell_f1"] * 0.5, p["tell_res_q"])
            * np.linspace(0.15, 1.0, int(round(p["tell_dur"] * SR))) ** 1.6
            * p["tell_amp"])

    shot = (bandpass(noise(0.040, rng), p["shot_lo"], p["shot_hi"])
            * env_perc(0.040, 0.0002, p["shot_tau"]) * p["shot_amp"])
    body = (saw_sweep(p["body_f0"], p["body_f1"], p["body_dur"], p["body_curve"])
            * env_perc(p["body_dur"], 0.0008, p["body_tau"]) * p["body_amp"])
    tail = (resonate(noise(p["tail_dur"], rng), p["tail_hz"], p["tail_q"])
            * env_perc(p["tail_dur"], 0.005, p["tail_tau"]) * p["tail_amp"])

    mix = soft_clip(layer(tell, at(p["tell_dur"], layer(shot, body, tail))), p["drive"])
    return declick(highpass(fit(mix, p["dur"]), p["hpf"]))


def s_enemy_projectile_loop(rng: np.random.Generator) -> np.ndarray:
    """S_Enemy_Projectile_Loop — boucle MONO (3D + doppler), -8 dB."""
    p = P["projectile_loop"]
    shape = shape_peaks(shape_band(p["lo"], p["hi"], p["order"], p["tilt"]),
                        p["peaks"], p["peak_q"], p["peak_amount"])
    x = loop_spectral(p["dur"], rng, shape)
    return loop_am(x, p["am_cycles"], p["am_depth"])


def s_enemy_projectile_whizz(rng: np.random.Generator) -> np.ndarray:
    """S_Enemy_Projectile_Whizz — 250 ms, 3D mono, -4 dB. Info critique."""
    p = P["projectile_whizz"]
    swept = sweep_bandpass(noise(p["dur"], rng), p["f0"], p["f1"],
                           p["width"], p["curve"])
    # Un passage : le maximum est au MILIEU, pas a l'attaque. Une enveloppe
    # percussive donnerait un impact, pas un frolement.
    n = len(swept)
    peak = int(p["peak_at"] * n)
    env = np.concatenate([np.linspace(0.0, 1.0, peak) ** 1.5,
                          np.linspace(1.0, 0.0, n - peak) ** 2.2])
    mix = highpass(fit(swept * env * p["amp"], p["dur"]), p["hpf"])
    return declick(mix)


def s_tank_step(rng: np.random.Generator) -> np.ndarray:
    """S_Tank_Step — 400 ms, 3D mono, -6 dB. Doit s'entendre a 40 m."""
    p = P["tank_step"]
    sub = (sine_sweep(p["sub_f0"], p["sub_f1"], p["sub_dur"], p["sub_curve"])
           * env_perc(p["sub_dur"], 0.0015, p["sub_tau"]) * p["sub_amp"])
    burst = (bandpass(noise(0.070, rng), p["burst_lo"], p["burst_hi"])
             * env_perc(0.070, 0.0003, p["burst_tau"]) * p["burst_amp"])
    # A 40 m l'attenuation a mange le sub : c'est CETTE couche qui avertit.
    metal = layer(*[ring(hz, p["dur"], tau)
                    for hz, tau in zip(p["metal_hz"], p["metal_tau"])]) * p["metal_amp"]
    mix = soft_clip(layer(sub, burst, metal), p["drive"])
    return declick(highpass(fit(mix, p["dur"]), p["hpf"]))


# --------------------------------------------------------------------------
# Joueur — §2.3
# --------------------------------------------------------------------------

def s_player_hurt(rng: np.random.Generator) -> np.ndarray:
    """S_Player_Hurt — 500 ms, 2D, 0 dB. Porte le Test 5."""
    p = P["player_hurt"]
    imp = (sine_sweep(p["imp_f0"], p["imp_f1"], p["imp_dur"], p["imp_curve"])
           * env_perc(p["imp_dur"], 0.0012, p["imp_tau"]) * p["imp_amp"])
    thwack = (bandpass(noise(0.050, rng), p["thwack_lo"], p["thwack_hi"])
              * env_perc(0.050, 0.0003, p["thwack_tau"]) * p["thwack_amp"])

    # L'inspiration coupee : un souffle qui monte, puis un arret NET.
    # C'est l'arret qui porte l'information, pas le souffle.
    ng = int(round(p["gasp_dur"] * SR))
    gasp = bandpass(noise(p["gasp_dur"], rng), p["gasp_lo"], p["gasp_hi"])
    genv = np.linspace(0.0, 1.0, ng) ** 0.7
    ncut = max(int(p["gasp_cut"] * SR), 1)
    genv[-ncut:] *= np.linspace(1.0, 0.0, ncut)
    gasp = gasp * genv * p["gasp_amp"]

    tail = (lowpass(noise(p["tail_dur"], rng), p["tail_lpf"])
            * env_perc(p["tail_dur"], 0.010, p["tail_tau"]) * p["tail_amp"])

    mix = soft_clip(layer(imp, thwack, at(p["gasp_at"], gasp), at(0.060, tail)),
                    p["drive"])
    return widen(declick(highpass(fit(mix, p["dur"]), p["hpf"])), rng, p["width"])


def s_player_death(rng: np.random.Generator) -> np.ndarray:
    """S_Player_Death — 900 ms, 2D, 0 dB. Coupure seche + descente generale."""
    p = P["player_death"]
    cut = (bandpass(noise(0.040, rng), p["cut_lo"], p["cut_hi"])
           * env_perc(0.040, 0.0002, p["cut_tau"]) * p["cut_amp"])
    fall = (sine_sweep(p["fall_f0"], p["fall_f1"], p["fall_dur"], p["fall_curve"])
            * env_perc(p["fall_dur"], 0.004, p["fall_tau"]) * p["fall_amp"])
    grain = (sweep_bandpass(noise(p["fall_dur"], rng), p["noise_f0"], p["noise_f1"],
                            p["noise_width"], p["fall_curve"])
             * env_perc(p["fall_dur"], 0.004, p["noise_tau"]) * p["noise_amp"])
    mix = soft_clip(layer(cut, fall, grain), p["drive"])
    return widen(declick(highpass(fit(mix, p["dur"]), p["hpf"])), rng, p["width"])


# --------------------------------------------------------------------------
# UI / Systeme — §2.4
# --------------------------------------------------------------------------

def s_checkpoint(rng: np.random.Generator) -> np.ndarray:
    """S_Checkpoint — 400 ms, 2D, -10 dB. "discret mais net"."""
    p = P["checkpoint"]
    kw = dict(partials=p["partials"], bright=p["bright"], attack=0.003)
    mix = fit(layer(tone(p["n1"], p["note_len"], p["tau"], **kw),
                    at(p["gap"], tone(p["n2"], p["note_len"], p["tau"], **kw))),
              p["dur"])
    return widen(declick(mix), rng, p["width"])


def s_level_complete(rng: np.random.Generator) -> np.ndarray:
    """S_LevelComplete — 1.5 s, 2D, -2 dB. Ascendant, et NON RESOLU."""
    p = P["level_complete"]
    arp = layer(*[at(i * p["arp_step"],
                     tone(m, p["dur"] - i * p["arp_step"], p["arp_tau"],
                          bright=p["bright"], attack=0.004))
                  for i, m in enumerate(p["arp"])])
    hold = at(p["hold_at"], chord(p["hold"], p["dur"] - p["hold_at"], p["hold_tau"],
                                  spread=0.022, bright=p["bright"],
                                  detune_cents=6.0)) * p["hold_amp"]
    sub = tone(p["sub"], p["dur"], 0.55, partials=(1.0, 0.15),
               bright=0.7) * p["sub_amp"]
    mix = fit(layer(arp, hold, sub), p["dur"])
    return widen(declick(mix), rng, p["width"])


def _rank_simple(key: str, rng: np.random.Generator) -> np.ndarray:
    """Rank D : suite de notes descendantes et etouffees."""
    p = P[key]
    mix = layer(*[at(i * p["step"],
                     tone(m, p["dur"] - i * p["step"], p["tau"],
                          partials=p["partials"], bright=p["bright"], attack=0.008))
                  for i, m in enumerate(p["notes"])]) * p["amp"]
    mix = lowpass(fit(mix, p["dur"]), p["lpf"])
    return widen(declick(mix), rng, p["width"])


def _rank_chord(key: str, rng: np.random.Generator) -> np.ndarray:
    """Ranks C et B : un accord, neutre puis majeur."""
    p = P[key]
    mix = chord(p["chord"], p["dur"], p["tau"], spread=p["spread"],
                bright=p["bright"], detune_cents=5.0, attack=0.005)
    if p["sub"]:
        mix = layer(mix, tone(p["sub"], p["dur"], p["tau"] * 0.8,
                              partials=(1.0, 0.12), bright=0.7) * 0.40)
    return widen(declick(fit(mix, p["dur"])), rng, p["width"])


def _rank_fanfare(key: str, rng: np.random.Generator) -> np.ndarray:
    """Ranks A et S : arpege puis accord tenu. S ajoute une nappe aigue."""
    p = P[key]
    arp = layer(*[at(i * p["arp_step"],
                     tone(m, max(p["dur"] - i * p["arp_step"], 0.05), p["arp_tau"],
                          partials=p["partials"], bright=p["bright"] + 0.15,
                          attack=0.003))
                  for i, m in enumerate(p["arp"])])
    held = at(p["chord_at"],
              chord(p["chord"], p["dur"] - p["chord_at"], p["chord_tau"],
                    spread=p["spread"], partials=p["partials"],
                    bright=p["bright"], detune_cents=7.0, attack=0.006))
    sub = tone(p["sub"], p["dur"], p["chord_tau"] * 0.9,
               partials=(1.0, 0.18), bright=0.65) * p["sub_amp"]

    parts = [arp, held, sub]
    if p["shimmer"]:
        air = (bandpass(noise(p["dur"], rng), 5000.0, 11000.0)
               * env_perc(p["dur"], 0.120, p["dur"] * 0.45) * p["shimmer"])
        parts.append(at(p["chord_at"], air))

    return widen(declick(fit(layer(*parts), p["dur"])), rng, p["width"])


def s_rank_d(rng): return _rank_simple("rank_D", rng)
def s_rank_c(rng): return _rank_chord("rank_C", rng)
def s_rank_b(rng): return _rank_chord("rank_B", rng)
def s_rank_a(rng): return _rank_fanfare("rank_A", rng)
def s_rank_s(rng): return _rank_fanfare("rank_S", rng)


# --------------------------------------------------------------------------
# Boss — §2.5. Un timbre par pattern d'attaque.
# --------------------------------------------------------------------------

def _boss_tell_a(rng: np.random.Generator) -> np.ndarray:
    """Pattern 01 — montee tonale : quelque chose se charge."""
    p = P["boss_tell"]
    src = saw_sweep(p["a_f0"], p["a_f1"], p["dur"], p["a_curve"])
    mix = resonate(src, p["a_f1"] * 0.6, p["a_q"]) * np.linspace(0.1, 1.0, len(src)) ** 1.4
    return declick(highpass(soft_clip(fit(mix, p["dur"]), p["drive"]), p["hpf"]))


def _boss_tell_b(rng: np.random.Generator) -> np.ndarray:
    """Pattern 02 — trois pulsations : quelque chose compte."""
    p = P["boss_tell"]
    pulses = [at(i * p["b_step"],
                 ring(p["b_hz"], p["b_tau"] * 5, p["b_tau"])
                 + ring(p["b_hz"] * 1.5, p["b_tau"] * 5, p["b_tau"] * 0.7) * 0.4)
              for i in range(p["b_pulses"])]
    return declick(highpass(soft_clip(fit(layer(*pulses), p["dur"]), p["drive"]),
                            p["hpf"]))


def _boss_tell_c(rng: np.random.Generator) -> np.ndarray:
    """Pattern 03 — grondement descendant : quelque chose arrive."""
    p = P["boss_tell"]
    src = saw_sweep(p["c_f0"], p["c_f1"], p["dur"], p["c_curve"])
    growl = 1.0 - p["c_depth"] * (0.5 + 0.5 * np.sin(
        2 * np.pi * p["c_growl"] * np.arange(len(src)) / SR))
    mix = src * growl * env_perc(p["dur"], 0.010, p["dur"] * 0.5)
    return declick(highpass(soft_clip(fit(mix, p["dur"]), p["drive"]), p["hpf"]))


# ==========================================================================
# CATALOGUE ET RENDU
# ==========================================================================

def _e(recipe, family, variants, seed, trim_out=True, loop=False, gain=0.0):
    """
    `gain` : dB appliques APRES la normalisation a -3 dBFS, en plus de l'ecart
    de gain propre a chaque variante.

    A n'utiliser que pour porter la colonne "dB" de SPEC_AUDIO §2 quand aucune
    Sound Class ne peut la porter (les SCL_* sont planifies en S1 et n'existent
    pas encore). Valeur = dB_du_son - dB_du_son_le_plus_fort_de_sa_famille.
    Le jour ou les SCL_* arrivent, ces gains reviennent a 0 et la hierarchie
    reprend son role : DEUX porteurs du meme ecart seraient un bug (R3).
    """
    return dict(recipe=recipe, family=family, variants=variants,
                seed=seed, trim=trim_out, loop=loop, gain=gain)


def _layers(recipes, family, seed, loop=True, trim_out=True):
    """
    Asset dont les index ne sont PAS des variantes.

    Deux cas dans ce projet : des couches a superposer (`S_Wind_Loop`) et un
    timbre par pattern (`S_Boss_AttackTell`). Dans les deux cas, ni pitch ni
    gain ne varient d'un index a l'autre — ce ne sont pas des alternatives
    interchangeables, et un noeud `Random` sur ces index serait un bug.
    """
    return dict(layers=recipes, family=family, seed=seed,
                loop=loop, trim=trim_out, gain=0.0)


# Les familles suivent 06_CONVENTIONS §5 : Content/OVERDRIVE/Audio/SFX/<Famille>/
CATALOG = {
    # --- Combat / Ennemi (§2.2, §2.3) ---
    "S_Laser_Fire":           _e(s_laser_fire,       "Combat",   VARIANTS_4, 1001),
    "S_Laser_Hit_Body":       _e(s_laser_hit_body,   "Combat",   VARIANTS_4, 2001),
    # trim=False : le micro-silence de tete EST le son. Le trim le mangerait.
    "S_Laser_Hit_Head":       _e(s_laser_hit_head,   "Combat",   VARIANTS_3, 3001, False),
    "S_Enemy_Death":          _e(s_enemy_death,      "Enemy",    VARIANTS_4, 4001),
    "S_Laser_Impact_Surface": _e(s_laser_impact_surface, "Combat", VARIANTS_4, 5001),
    "S_Enemy_Hit":            _e(s_enemy_hit,        "Enemy",    VARIANTS_5, 6001),
    "S_Heat_Warning":         _e(s_heat_warning,     "Combat",   VARIANTS_2, 7001),

    # --- Mouvement (§2.1) ---
    # trim=False : le trim mangeait la rampe d'attaque de 24 ms (elle est sous
    # -60 dBFS de la crete), ce qui rendait au joueur un son "sec" alors que la
    # fiche demande "attaque douce". gain=-5 : cf. la cle "gain" de P["jump"].
    "S_Jump":                 _e(s_jump,             "Movement", VARIANTS_3, 8001,
                                 trim_out=False, gain=P["jump"]["gain"]),
    "S_Land_Light":           _e(s_land_light,       "Movement", VARIANTS_3, 8101),
    "S_Land_Heavy":           _e(s_land_heavy,       "Movement", VARIANTS_3, 8201),
    "S_Dash":                 _e(s_dash,             "Movement", VARIANTS_2, 8301),
    "S_Dash_Ready":           _e(s_dash_ready,       "Movement", VARIANTS_1, 8401),
    "S_Slide_Start":          _e(s_slide_start,      "Movement", VARIANTS_2, 8501),
    "S_Slide_End":            _e(s_slide_end,        "Movement", VARIANTS_2, 8601),
    "S_WallRide_Enter":       _e(s_wallride_enter,   "Movement", VARIANTS_2, 8701),
    "S_WallJump":             _e(s_walljump,         "Movement", VARIANTS_2, 8801),

    # --- Boucles : ni trim ni fade, sinon le raccord claque ---
    "S_Slide_Loop":           _e(s_slide_loop,       "Movement", VARIANTS_1, 9001,
                                 trim_out=False, loop=True),
    "S_WallRide_Loop":        _e(s_wallride_loop,    "Movement", VARIANTS_1, 9101,
                                 trim_out=False, loop=True),
    # 01 = lit rose, 02 = couche 3-6 kHz. Deux COUCHES (§2.1), pas deux variantes.
    "S_Wind_Loop":            _layers((s_wind_low, s_wind_high), "Movement", 9201),

    # --- Melee et impact (§2.2) ---
    "S_Melee_Swing":          _e(s_melee_swing,      "Combat",   VARIANTS_3, 10001),
    "S_Melee_Hit":            _e(s_melee_hit,        "Combat",   VARIANTS_3, 10101),
    "S_WallSlam":             _e(s_wallslam,         "Combat",   VARIANTS_3, 10201),

    # --- Chaleur (§2.2) ---
    "S_Overheat":             _e(s_overheat,         "Combat",   VARIANTS_1, 10301,
                                 trim_out=False),   # la coupure finale EST le son
    "S_Heat_Ready":           _e(s_heat_ready,       "Combat",   VARIANTS_1, 10401),

    # --- Ennemi (§2.3), tous 3D donc mono ---
    "S_Enemy_Alert":          _e(s_enemy_alert,      "Enemy",    VARIANTS_4, 11001),
    "S_Enemy_Shoot":          _e(s_enemy_shoot,      "Enemy",    VARIANTS_3, 11101),
    "S_Enemy_Projectile_Whizz": _e(s_enemy_projectile_whizz, "Enemy", VARIANTS_3, 11201),
    "S_Tank_Step":            _e(s_tank_step,        "Enemy",    VARIANTS_4, 11301),
    "S_Enemy_Projectile_Loop": _e(s_enemy_projectile_loop, "Enemy", VARIANTS_1, 11401,
                                  trim_out=False, loop=True),

    # --- Joueur (§2.3) ---
    "S_Player_Hurt":          _e(s_player_hurt,      "Enemy",    VARIANTS_3, 12001),
    "S_Player_Death":         _e(s_player_death,     "Enemy",    VARIANTS_1, 12101),

    # --- UI / Systeme (§2.4) ---
    "S_Checkpoint":           _e(s_checkpoint,       "UI",       VARIANTS_1, 13001),
    "S_LevelComplete":        _e(s_level_complete,   "UI",       VARIANTS_1, 13101),
    "S_Stinger_Rank_D":       _e(s_rank_d,           "UI",       VARIANTS_1, 13201),
    "S_Stinger_Rank_C":       _e(s_rank_c,           "UI",       VARIANTS_1, 13301),
    "S_Stinger_Rank_B":       _e(s_rank_b,           "UI",       VARIANTS_1, 13401),
    "S_Stinger_Rank_A":       _e(s_rank_a,           "UI",       VARIANTS_1, 13501),
    "S_Stinger_Rank_S":       _e(s_rank_s,           "UI",       VARIANTS_1, 13601),

    # --- Boss (§2.5) : un timbre par pattern, PAS des variantes ---
    "S_Boss_AttackTell":      _layers((_boss_tell_a, _boss_tell_b, _boss_tell_c),
                                      "Boss", 14001, loop=False),
}


def render(name: str) -> list[Path]:
    e = CATALOG[name]
    family, seed0 = e["family"], e["seed"]
    written = []

    if "layers" in e:
        jobs = [(fn, 0.0, 0.0) for fn in e["layers"]]
    else:
        jobs = [(e["recipe"], s, g) for s, g in e["variants"]]

    for i, (recipe, semis, db) in enumerate(jobs, start=1):
        x = recipe(np.random.default_rng(seed0 + i))

        if not e["loop"]:
            # Une boucle ne se transpose pas (le re-echantillonnage change sa
            # duree, donc son raccord avec le timer qui la pilote) et ne se
            # trime pas (le silence de tete/queue n'existe pas).
            if x.ndim == 2:
                x = np.stack([pitch_shift(x[:, c], semis) for c in range(x.shape[1])],
                             axis=1)
                if e["trim"]:
                    mono = x.sum(axis=1)
                    keep = np.flatnonzero(
                        np.abs(mono) > 10 ** (-60 / 20) * np.max(np.abs(mono)))
                    x = x[keep[0]:keep[-1] + 1] if len(keep) else x
            else:
                x = pitch_shift(x, semis)
                if e["trim"]:
                    x = trim(x)

        # normaliser d'abord (SPEC_AUDIO §7), puis appliquer l'ecart de gain
        # de la variante : sinon la normalisation l'annulerait.
        x = gain_db(normalize(x, -3.0), db + e.get("gain", 0.0))

        path = OUT / family / f"{name}_{i:02d}.wav"
        write_wav(path, x)
        written.append(path)
        tag = "BOUCLE" if e["loop"] else ("stereo" if x.ndim == 2 else "mono  ")
        print(f"  {path.name:30s} {len(x)/SR*1000:7.1f} ms  {tag}  "
              f"crete {peak_dbfs(x):+.1f} dBFS")
    return written


def main(argv: list[str]) -> int:
    names = argv[1:] or list(CATALOG)
    unknown = [n for n in names if n not in CATALOG]
    if unknown:
        print(f"Inconnu : {', '.join(unknown)}\nDisponible : {', '.join(CATALOG)}")
        return 1
    for name in names:
        print(f"\n{name}")
        render(name)
    print(f"\n-> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
