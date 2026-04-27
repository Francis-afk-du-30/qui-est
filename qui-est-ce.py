"""
QUI-EST-CE ? v6.0
Mode 1 – Nous devinons    : l'ordi choisit, le joueur pose des questions
Mode 2 – L'ordi devine    : le joueur choisit, l'ordi pose des questions
Mode 3 – Joueur VS Joueur : deux joueurs s'affrontent
R = rejouer  |  Échap = menu  |  O/N = OUI/NON (mode 2)
"""

import pygame, random
from math import ceil
from dico2 import PERSONNAGES

# ── Modes ──────────────────────────────────────────────────────────────
MENU = "menu"
NOUS = "nous_devinons"
ORDI = "ordi_devine"
JVJ  = "joueur_vs_joueur"

# ── Mise en page ───────────────────────────────────────────────────────
ESP_CARTE      = 10
MARGE_NOM      = 32
RATIO_IMG      = 4/3
H_PANNEAU      = 215
H_BARRE        = 60
OFFSET_JVJ     = 25
FPS            = 60
DELAI_ORDI_MS  = 1500

# ── Couleurs ───────────────────────────────────────────────────────────
TEAL_FONCE  = (  0,  90,  83)
TEAL_MOYEN  = (  0, 124, 111)
TEAL_CLAIR  = (148, 216, 200)
FOND_JEU    = (240, 243, 248)
PANNEAU     = (255, 255, 255)
CARTE_OK    = (255, 255, 255)
CARTE_ELIM  = (208, 212, 218)
BORDURE     = (220, 224, 230)
TEXTE       = ( 30,  35,  45)
TEXTE_ELIM  = (150, 155, 165)
ROUGE       = (220,  58,  58)
ORANGE      = (240, 130,  40)
JAUNE       = (255, 215,   0)
GRIS_BTN    = ( 68,  70,  78)
FOND_MENU   = TEAL_MOYEN
BTN_MENU    = TEAL_FONCE
BARRE_FOND  = ( 18,  24,  40)
COUL_J1     = TEAL_MOYEN
COUL_J2     = (  0, 160, 140)
CAT_COULEURS     = [TEAL_FONCE, (100, 70, 180), (200, 65, 130), ORANGE]
ORDRE_CATEGORIES = ["accessoire", "photo", "personne", "lieu"]
LABELS_COURTS = {
    "casque/écouteur": "Casque/écout.",
    "casque/ecouteur": "Casque/écout.",
    "couvre-chef":     "Couvre-chef",
    "de classe":       "De classe",
    "gros plan":       "Gros plan",
    "fond neutre":     "Fond neutre",
    "cheveux longs":   "Ch. longs",
    "prénom fin A-M":  "Prénom fin A-M",
}

# ── Pygame ─────────────────────────────────────────────────────────────
pygame.init()
_info   = pygame.display.Info()
ecran   = pygame.display.set_mode((_info.current_w - 20, _info.current_h - 100), pygame.RESIZABLE)
pygame.display.set_caption("Qui-est-ce ?")
horloge = pygame.time.Clock()

P_NOM   = pygame.font.Font(None, 26)
P_BTN_Q = pygame.font.Font(None, 20)
P_CAT   = pygame.font.Font(None, 30)
P_TITRE = pygame.font.Font(None, 34)
P_MSG   = pygame.font.Font(None, 24)
P_MENU  = pygame.font.Font(None, 68)
P_YN    = pygame.font.Font(None, 48)
P_GRAND = pygame.font.Font(None, 42)

# ── État global ────────────────────────────────────────────────────────
class Partie:
    mode          = MENU
    rects_cartes  = {}
    rects_boutons = {}
    rects_menu    = {}
    cache_images  = {}
    message       = ""
    victoire      = False
    # mode 1
    perso_secret  = None
    candidats     = []
    elimines      = set()
    derniere_q    = None
    joueur_perdu  = False
    # mode 2
    questions_ordi    = []
    en_attente        = False
    question_courante = None
    t_derniere_q      = 0
    nb_questions      = 0
    en_confirmation   = False
    candidats_finaux  = []
    ordi_perdu        = False
    attente_reveal    = False
    # mode 3
    joueur_actif       = 1
    perso_j1           = None
    perso_j2           = None
    elimines_j1        = set()
    elimines_j2        = set()
    phase_selection    = True
    question_jvj       = None
    mode_deviner       = False
    tours_j1           = 0
    tours_j2           = 0
    score_j1           = 0
    score_j2           = 0
    jvj_devinette_auto = False

partie = Partie()

# ── Utilitaires données ────────────────────────────────────────────────
def carac(nom, question):
    resultat = None
    for dico in PERSONNAGES.get(nom, []):
        if question in dico:
            resultat = dico[question]
    return resultat

def categories_questions():
    cats = {c: [] for c in ORDRE_CATEGORIES}
    vues = set()
    for dico in next(iter(PERSONNAGES.values())):
        for q in dico:
            if q not in vues:
                vues.add(q)
                cat = q.split(" : ")[0].strip() if " : " in q else "autre"
                if cat in cats:
                    cats[cat].append(q)
    return {c: qs for c, qs in cats.items() if qs}

def label(question):
    if " : " not in question:
        return question.capitalize()
    droite = question.split(" : ")[1].strip()
    return LABELS_COURTS.get(droite, droite.capitalize())

def tous_identiques(liste):
    if len(liste) <= 1:
        return False
    ref = frozenset((q, v) for d in PERSONNAGES[liste[0]] for q, v in d.items())
    return all(frozenset((q, v) for d in PERSONNAGES[n] for q, v in d.items()) == ref for n in liste[1:])

def meilleure_question():
    meilleure, score_max = None, -1
    for q in partie.questions_ordi:
        nb_oui = sum(1 for n in partie.candidats if carac(n, q) == "oui")
        score  = min(nb_oui, len(partie.candidats) - nb_oui)
        if score > score_max:
            score_max, meilleure = score, q
    return meilleure

def nb_actifs(elims):
    return sum(1 for n in PERSONNAGES if n not in elims)

# ── Utilitaires images ─────────────────────────────────────────────────
def charger_image(nom, larg, haut):
    cle = (nom, larg, haut)
    if cle not in partie.cache_images:
        try:
            img = pygame.image.load(f"img/{nom}.jpg").convert()
        except pygame.error:
            img = pygame.Surface((larg, haut))
            img.fill((210, 214, 220))
            t   = P_TITRE.render(nom[0].upper(), True, (165, 170, 180))
            img.blit(t, (larg//2 - t.get_width()//2, haut//2 - t.get_height()//2))
        partie.cache_images[cle] = pygame.transform.scale(img, (larg, haut))
    return partie.cache_images[cle]

# ── Réinitialisation ───────────────────────────────────────────────────
def reset():
    partie.message            = ""
    partie.victoire           = False
    partie.perso_secret       = None
    partie.candidats          = list(PERSONNAGES.keys())
    partie.elimines           = set()
    partie.derniere_q         = None
    partie.joueur_perdu       = False
    partie.en_attente         = False
    partie.question_courante  = None
    partie.nb_questions       = 0
    partie.en_confirmation    = False
    partie.candidats_finaux   = []
    partie.ordi_perdu         = False
    partie.attente_reveal     = False
    partie.question_jvj       = None
    partie.mode_deviner       = False
    partie.jvj_devinette_auto = False
    partie.cache_images.clear()

def init_nous():
    reset()
    partie.mode         = NOUS
    partie.perso_secret = random.choice(partie.candidats)
    partie.message      = "L'ordi a choisi un personnage. Pose des questions !"

def init_ordi():
    reset()
    partie.mode           = ORDI
    partie.questions_ordi = [q for qs in categories_questions().values() for q in qs]
    partie.t_derniere_q   = pygame.time.get_ticks()
    partie.message        = "Choisis un personnage dans ta tête. L'ordi va deviner !"

def init_jvj():
    reset()
    partie.mode            = JVJ
    partie.joueur_actif    = 1
    partie.perso_j1        = None
    partie.perso_j2        = None
    partie.elimines_j1     = set()
    partie.elimines_j2     = set()
    partie.phase_selection = True
    partie.mode_deviner    = False
    partie.tours_j1        = 0
    partie.tours_j2        = 0
    partie.message         = "Joueur 1 : clique sur TON personnage secret !"

def reinit():
    if   partie.mode == NOUS: init_nous()
    elif partie.mode == ORDI: init_ordi()
    elif partie.mode == JVJ:  init_jvj()

# ── Logique mode 1 ─────────────────────────────────────────────────────
def appliquer_question(question):
    if partie.victoire or partie.joueur_perdu or partie.perso_secret is None:
        return
    rep = carac(partie.perso_secret, question)
    if rep is None:
        return
    nb_av             = len(partie.candidats)
    partie.candidats  = [n for n in partie.candidats if carac(n, question) == rep]
    partie.elimines   = {n for n in PERSONNAGES if n not in partie.candidats}
    partie.derniere_q = question
    rep_txt           = "OUI" if rep == "oui" else "NON"
    nb_elim           = nb_av - len(partie.candidats)
    partie.message    = f"« {label(question)} »  →  {rep_txt}   •   {nb_elim} éliminé(s)"
    if len(partie.candidats) == 1:
        partie.victoire     = True
        partie.perso_secret = partie.candidats[0]
        partie.message      = f"Gagné ! C'était {partie.perso_secret} !"

def joueur_s_est_trompe(nom_vrai):
    partie.joueur_perdu   = True
    partie.perso_secret   = nom_vrai
    partie.attente_reveal = False
    partie.message        = f"Dommage ! Ton perso était {nom_vrai}. L'ordi a gagné !"

# ── Logique mode 2 ─────────────────────────────────────────────────────
def ordi_pose_question():
    if partie.victoire or partie.ordi_perdu or not partie.questions_ordi:
        return
    q = meilleure_question()
    if not q:
        return
    partie.questions_ordi.remove(q)
    partie.question_courante = q
    partie.en_attente        = True
    partie.message           = f"L'ordi demande : « {label(q)} » ?   →   OUI (O) / NON (N)"

def reponse_joueur(rep):
    if not partie.en_attente or partie.en_confirmation:
        return
    nb_av            = len(partie.candidats)
    partie.candidats = [n for n in partie.candidats if carac(n, partie.question_courante) == rep]
    partie.elimines  = {n for n in PERSONNAGES if n not in partie.candidats}
    partie.en_attente    = False
    partie.t_derniere_q  = pygame.time.get_ticks()
    partie.nb_questions += 1
    if len(partie.candidats) == 0:
        partie.message = "Plus de candidats ! Tu as peut-être mal répondu. Nouvelle partie ?"
    elif len(partie.candidats) == 1 or tous_identiques(partie.candidats):
        partie.candidats_finaux = list(partie.candidats)
        partie.en_confirmation  = True
        partie.en_attente       = True
        noms = " ou ".join(partie.candidats_finaux)
        partie.message = f"L'ordi propose : {noms} ?   →   OUI / NON"
    else:
        nb_elim        = nb_av - len(partie.candidats)
        partie.message = f"{nb_elim} éliminé(s). Reste {len(partie.candidats)}."

def confirmation(oui):
    partie.en_confirmation = False
    partie.en_attente      = False
    if oui:
        partie.victoire     = True
        partie.perso_secret = partie.candidats_finaux[0]
        noms = " / ".join(partie.candidats_finaux)
        partie.message = f"L'ordi a gagné ! C'était {noms} !"
    else:
        partie.candidats_finaux = []
        partie.t_derniere_q     = pygame.time.get_ticks()
        partie.message = "Faux ! Clique sur « L'ordi s'est trompé » pour révéler."

def ordi_s_est_trompe(nom_vrai):
    partie.ordi_perdu     = True
    partie.perso_secret   = nom_vrai
    partie.attente_reveal = False
    partie.message        = f"L'ordi s'est planté ! Ton personnage était {nom_vrai}."

# ── Logique mode 3 ─────────────────────────────────────────────────────
def jvj_choisir_perso(nom):
    if not partie.phase_selection:
        return
    if partie.joueur_actif == 1 and partie.perso_j1 is None:
        partie.perso_j1        = nom
        partie.phase_selection = False
        partie.message         = "Joueur 1 a choisi ! Joueur 2, regarde ailleurs. Clic n'importe où."
    elif partie.joueur_actif == 2 and partie.perso_j2 is None:
        partie.perso_j2        = nom
        partie.phase_selection = False
        partie.joueur_actif    = 1
        partie.message         = "C'est parti ! Joueur 1 : pose une question ou clique « Deviner »."

def jvj_poser_question(question):
    if partie.phase_selection or partie.victoire or partie.en_attente:
        return
    adversaire          = 2 if partie.joueur_actif == 1 else 1
    partie.question_jvj = question
    partie.en_attente   = True
    partie.message      = f"Joueur {adversaire} : ton perso a « {label(question)} » ?   →   OUI / NON"

def jvj_reponse_adversaire(rep):
    if not partie.en_attente or partie.question_jvj is None:
        return
    q      = partie.question_jvj
    joueur = partie.joueur_actif
    if joueur == 1:
        nb_av = nb_actifs(partie.elimines_j1)
        for n in PERSONNAGES:
            if carac(n, q) != rep:
                partie.elimines_j1.add(n)
        nb_ap = nb_actifs(partie.elimines_j1)
        partie.tours_j1 += 1
    else:
        nb_av = nb_actifs(partie.elimines_j2)
        for n in PERSONNAGES:
            if carac(n, q) != rep:
                partie.elimines_j2.add(n)
        nb_ap = nb_actifs(partie.elimines_j2)
        partie.tours_j2 += 1
    nb_elim             = nb_av - nb_ap
    partie.en_attente   = False
    partie.question_jvj = None
    suivant             = 2 if joueur == 1 else 1
    partie.joueur_actif = suivant
    elims_suivant = partie.elimines_j1 if suivant == 1 else partie.elimines_j2
    restants      = [n for n in PERSONNAGES if n not in elims_suivant]
    if len(restants) == 1:
        partie.jvj_devinette_auto = True
        partie.en_attente         = True
        partie.question_jvj       = restants[0]
        partie.message = (f"Joueur {suivant} : il ne reste que {restants[0]} — "
                          f"C'est ton personnage adverse ?   →   OUI / NON")
    else:
        partie.message = (f"{nb_elim} carte(s) éliminée(s).  "
                          f"Au tour de Joueur {suivant} : pose une question ou devine !")

def jvj_deviner(nom_clique):
    if partie.phase_selection or partie.victoire or partie.en_attente or not partie.mode_deviner:
        return
    partie.mode_deviner = False
    joueur              = partie.joueur_actif
    adversaire          = 2 if joueur == 1 else 1
    cible               = partie.perso_j2 if joueur == 1 else partie.perso_j1
    partie.victoire     = True
    if nom_clique == cible:
        partie.score_j1 += int(joueur == 1)
        partie.score_j2 += int(joueur == 2)
        partie.message   = f"Joueur {joueur} a gagné ! C'était bien {cible} !"
    else:
        partie.score_j1 += int(adversaire == 1)
        partie.score_j2 += int(adversaire == 2)
        partie.message   = (f"Joueur {joueur} s'est trompé ! C'était {cible}, pas {nom_clique}."
                            f" Joueur {adversaire} gagne !")

def jvj_confirmer_devinette(oui):
    if not partie.jvj_devinette_auto:
        return
    nom_propose               = partie.question_jvj
    partie.jvj_devinette_auto = False
    partie.en_attente         = False
    partie.question_jvj       = None
    joueur                    = partie.joueur_actif
    adversaire                = 2 if joueur == 1 else 1
    cible                     = partie.perso_j2 if joueur == 1 else partie.perso_j1
    partie.victoire           = True
    if oui and nom_propose == cible:
        partie.score_j1 += int(joueur == 1)
        partie.score_j2 += int(joueur == 2)
        partie.message   = f"Joueur {joueur} a gagné ! C'était bien {cible} !"
    else:
        partie.score_j1 += int(adversaire == 1)
        partie.score_j2 += int(adversaire == 2)
        partie.message   = (f"Joueur {joueur} s'est trompé ! C'était {cible}."
                            f" Joueur {adversaire} gagne !")

# ── Primitives dessin ──────────────────────────────────────────────────
def btn(surf, rect, coul, texte, police, coul_txt=(255, 255, 255), rayon=7):
    pygame.draw.rect(surf, coul, rect, border_radius=rayon)
    t = police.render(texte, True, coul_txt)
    surf.blit(t, (rect.x + (rect.width - t.get_width()) // 2,
                  rect.y + (rect.height - t.get_height()) // 2))

def badge(surf, x, y, texte, coul, police=None):
    p = police or P_TITRE
    t = p.render(texte, True, (255, 255, 255))
    r = pygame.Rect(x, y, t.get_width() + 20, t.get_height() + 8)
    pygame.draw.rect(surf, coul, r, border_radius=6)
    surf.blit(t, (r.x + 10, r.y + 4))
    return r

def voile(alpha=150):
    lf, hf = ecran.get_size()
    s = pygame.Surface((lf, hf), pygame.SRCALPHA)
    s.fill((0, 0, 0, alpha))
    ecran.blit(s, (0, 0))

def centrer(t, y):
    ecran.blit(t, (ecran.get_size()[0] // 2 - t.get_width() // 2, y))

# ── Cartes du plateau ──────────────────────────────────────────────────
def disposition(h_zone):
    lf   = ecran.get_size()[0]
    nb   = len(PERSONNAGES)
    best = None
    for nc in range(2, nb + 1):
        nl  = ceil(nb / nc)
        w   = (lf - ESP_CARTE * (nc + 1)) // nc
        h   = int(w * RATIO_IMG)
        tot = nl * (h + MARGE_NOM + ESP_CARTE) + ESP_CARTE
        if tot <= h_zone and (best is None or w > best[0]):
            best = (w, h, nc, nl)
    if best is None:
        w    = max(30, (lf - ESP_CARTE * (nb + 1)) // nb)
        best = (w, int(w * RATIO_IMG), nb, 1)
    return best

def dessiner_carte(nom, x, y, larg, haut, elim, surb=False, cs=None):
    r  = pygame.Rect(x, y, larg, haut + MARGE_NOM)
    rs = r.copy(); rs.x += 2; rs.y += 2
    pygame.draw.rect(ecran, (195, 200, 210), rs, border_radius=8)
    pygame.draw.rect(ecran, CARTE_ELIM if elim else CARTE_OK, r, border_radius=8)
    ecran.blit(charger_image(nom, larg, haut), (x, y))
    if elim:
        ov = pygame.Surface((larg, haut), pygame.SRCALPHA)
        ov.fill((230, 232, 238, 160))
        ecran.blit(ov, (x, y))
        ep = max(3, larg // 10)
        mg = max(8, larg // 8)
        pygame.draw.line(ecran, ROUGE, (x+mg, y+mg),      (x+larg-mg, y+haut-mg), ep)
        pygame.draw.line(ecran, ROUGE, (x+larg-mg, y+mg), (x+mg,      y+haut-mg), ep)
    coul_b = (cs if cs is not None else JAUNE) if surb else BORDURE
    ep_b   = 4 if surb else 1
    pygame.draw.rect(ecran, coul_b, r, ep_b, border_radius=8)
    t = P_NOM.render(nom, True, TEXTE if not elim else TEXTE_ELIM)
    ecran.blit(t, (x + (larg - t.get_width()) // 2, y + haut + 6))
    partie.rects_cartes[nom] = r

def etat_carte(nom, elims):
    en_fin = partie.victoire or partie.ordi_perdu or partie.joueur_perdu
    if en_fin and partie.mode == JVJ and nom in (partie.perso_j1, partie.perso_j2):
        return False, True, TEAL_CLAIR
    elim = nom in elims
    surb = False
    cs   = None
    if en_fin:
        if partie.mode in (NOUS, ORDI) and nom == partie.perso_secret:
            surb = True
            cs   = TEAL_CLAIR if (partie.victoire or partie.ordi_perdu) else ORANGE
    elif partie.mode == ORDI and partie.en_confirmation and nom in partie.candidats_finaux:
        surb, cs = True, JAUNE
    elif partie.mode == JVJ and not partie.phase_selection and not elim:
        mon_perso = partie.perso_j1 if partie.joueur_actif == 1 else partie.perso_j2
        if nom == mon_perso:
            surb = True
            cs   = COUL_J1 if partie.joueur_actif == 1 else COUL_J2
    return elim, surb, cs

def h_zone_plateau():
    lf, hf  = ecran.get_size()
    h_dispo = hf - 10
    if partie.mode == JVJ:
        h_dispo -= H_BARRE + OFFSET_JVJ
        jeu_actif = (not partie.phase_selection
                     and partie.perso_j2 is not None
                     and not partie.victoire)
        if jeu_actif:
            h_dispo -= H_PANNEAU
    else:
        h_dispo -= H_PANNEAU
    return h_dispo

def dessiner_plateau():
    ecran.fill(FOND_JEU)
    partie.rects_cartes.clear()
    wi, hi, nc, _ = disposition(h_zone_plateau())
    elims = (partie.elimines_j1 if partie.joueur_actif == 1 else partie.elimines_j2) \
            if partie.mode == JVJ else partie.elimines
    offset_y = OFFSET_JVJ if partie.mode == JVJ else 0
    for idx, nom in enumerate(PERSONNAGES):
        px = ESP_CARTE + (idx % nc) * (wi + ESP_CARTE)
        py = offset_y + ESP_CARTE + (idx // nc) * (hi + MARGE_NOM + ESP_CARTE)
        elim, surb, cs = etat_carte(nom, elims)
        dessiner_carte(nom, px, py, wi, hi, elim, surb, cs)

# ── Panneau de questions ───────────────────────────────────────────────
def dessiner_panneau(y_haut):
    lf = ecran.get_size()[0]
    pygame.draw.rect(ecran, PANNEAU, (0, y_haut, lf, H_PANNEAU))
    pygame.draw.line(ecran, BORDURE, (0, y_haut), (lf, y_haut), 2)
    r_badge = _badge_panneau(y_haut)
    y_sep   = r_badge.bottom + 8
    pygame.draw.line(ecran, BORDURE, (12, y_sep), (lf - 12, y_sep), 1)
    _boutons_action_panneau(y_haut)
    h_tuiles = H_PANNEAU - (y_sep - y_haut) - 38
    if partie.en_attente and partie.mode == ORDI:
        _oui_non_panneau(y_haut)
    elif not (partie.mode == JVJ and partie.en_attente):
        if not partie.en_attente and not partie.victoire and not partie.ordi_perdu and not partie.joueur_perdu:
            _tuiles_questions(y_sep + 6, h_tuiles)

def _badge_panneau(y_haut):
    if partie.mode == JVJ:
        cj  = COUL_J1 if partie.joueur_actif == 1 else COUL_J2
        lbl = f"Joueur {partie.joueur_actif}"
        msg = partie.message if partie.en_attente else "Pose une question  OU  clique « Deviner »"
    else:
        lbl = f"{len(partie.candidats)} / {len(PERSONNAGES)}"
        cj  = TEAL_CLAIR if (partie.victoire or partie.joueur_perdu) else ORANGE if partie.ordi_perdu else TEAL_MOYEN
        msg = partie.message
    r = badge(ecran, 14, y_haut + 10, lbl, cj)
    ecran.blit(P_MSG.render(msg, True, TEXTE), (r.right + 14, y_haut + 14))
    return r

def _oui_non_panneau(y_haut):
    lf     = ecran.get_size()[0]
    lw, lh = 155, 58
    y      = y_haut + 28
    ro     = pygame.Rect(lf//2 - lw - 12, y, lw, lh)
    rn     = pygame.Rect(lf//2 + 12,      y, lw, lh)
    btn(ecran, ro, TEAL_MOYEN, "OUI", P_YN)
    btn(ecran, rn, ROUGE,      "NON", P_YN)
    partie.rects_boutons["OUI"] = ro
    partie.rects_boutons["NON"] = rn

def _boutons_action_panneau(y_haut):
    lf  = ecran.get_size()[0]
    hb  = P_MSG.get_height() + 10
    yb  = y_haut + H_PANNEAU - hb - 10
    xc  = lf
    for cle, texte, coul in [
        ("QUITTER", "✕ Quitter",         GRIS_BTN),
        ("RESET",   "↺ Nouvelle partie", ROUGE),
    ]:
        lw = P_MSG.render(texte, True, (0, 0, 0)).get_width() + 22
        xc -= lw + (10 if cle == "QUITTER" else 8)
        r   = pygame.Rect(xc, yb, lw, hb)
        btn(ecran, r, coul, texte, P_MSG)
        partie.rects_boutons[cle] = r
    if partie.mode == NOUS and not partie.victoire and not partie.joueur_perdu:
        texte = "💀 Je me suis trompé !"
        lw    = P_MSG.render(texte, True, (0, 0, 0)).get_width() + 22
        r     = pygame.Rect(14, yb, lw, hb)
        btn(ecran, r, ORANGE, texte, P_MSG)
        partie.rects_boutons["PERDU"] = r
    if partie.mode == ORDI and not partie.victoire and not partie.ordi_perdu:
        texte = "💀 L'ordi s'est trompé !"
        lw    = P_MSG.render(texte, True, (0, 0, 0)).get_width() + 22
        r     = pygame.Rect(14, yb, lw, hb)
        btn(ecran, r, ORANGE, texte, P_MSG)
        partie.rects_boutons["PERDU"] = r

def _tuiles_questions(y_haut, h_tuile):
    lf   = ecran.get_size()[0]
    cats = categories_questions()
    nb   = len(cats)
    if nb == 0:
        return
    mg  = 8
    lw  = (lf - mg * (nb + 1)) // nb
    for i, (nom_cat, questions) in enumerate(cats.items()):
        xt   = mg + i * (lw + mg)
        coul = CAT_COULEURS[i % len(CAT_COULEURS)]
        _tuile(nom_cat, questions, xt, y_haut, lw, h_tuile, coul)

def _tuile(nom_cat, questions, x, y, lw, lh, coul):
    pygame.draw.rect(ecran, coul, pygame.Rect(x, y, lw, lh), border_radius=9)
    t = P_CAT.render(nom_cat.upper(), True, (255, 255, 255))
    ecran.blit(t, (x + (lw - t.get_width()) // 2, y + 8))
    y_lig = y + t.get_height() + 16
    pygame.draw.line(ecran, (255, 255, 255), (x + 10, y_lig), (x + lw - 10, y_lig), 1)
    for question, bx, by in _positions_boutons(questions, x, y_lig + 8, lw):
        _btn_question(question, bx, by, coul)

def _positions_boutons(questions, x_tuile, y_dep, lw):
    x_max  = x_tuile + lw - 6
    xc, yc = x_tuile + 8, y_dep
    result = []
    for q in questions:
        lq = P_BTN_Q.render(label(q), True, (0, 0, 0)).get_width() + 14
        hq = P_BTN_Q.get_height() + 8
        if xc + lq > x_max and xc > x_tuile + 8:
            xc  = x_tuile + 8
            yc += hq + 5
        result.append((q, xc, yc))
        xc += lq + 5
    return result

def _btn_question(question, x, y, coul_tuile):
    texte     = label(question)
    t         = P_BTN_Q.render(texte, True, (255, 255, 255))
    lw, lh    = t.get_width() + 14, t.get_height() + 8
    r         = pygame.Rect(x, y, lw, lh)
    est_actif = question in (partie.derniere_q, partie.question_jvj)
    if est_actif:
        pygame.draw.rect(ecran, (255, 255, 255), r, border_radius=5)
        t = P_BTN_Q.render(texte, True, coul_tuile)
    else:
        ov = pygame.Surface((lw, lh), pygame.SRCALPHA)
        ov.fill((255, 255, 255, 35))
        ecran.blit(ov, (x, y))
        pygame.draw.rect(ecran, (255, 255, 255), r, 1, border_radius=5)
    ecran.blit(t, (x + 7, y + 4))
    partie.rects_boutons[question] = r

# ── Barre mode 3 ───────────────────────────────────────────────────────
def dessiner_barre_jvj():
    lf, hf = ecran.get_size()
    yb     = hf - H_BARRE
    pygame.draw.rect(ecran, BARRE_FOND, (0, yb, lf, H_BARRE))
    cj     = COUL_J1 if partie.joueur_actif == 1 else COUL_J2
    pygame.draw.rect(ecran, cj, (0, yb, 5, H_BARRE))
    hbtn   = 34
    ybtn   = yb + (H_BARRE - hbtn) // 2
    x_lim  = _btns_permanents_barre(lf, ybtn, hbtn)
    if partie.victoire:
        _barre_victoire(yb, cj)
    elif partie.phase_selection:
        _barre_selection(yb)
    elif partie.en_attente:
        _barre_attente(yb, ybtn, hbtn)
    else:
        _barre_tour(yb, ybtn, hbtn, cj, x_lim)

def _btns_permanents_barre(lf, ybtn, hbtn):
    xc = lf
    for cle, texte, coul in [
        ("QUITTER", "✕ Quitter",         GRIS_BTN),
        ("RESET",   "↺ Nouvelle partie", ROUGE),
    ]:
        lw = P_MSG.render(texte, True, (0, 0, 0)).get_width() + 20
        xc -= lw + 8
        r   = pygame.Rect(xc, ybtn, lw, hbtn)
        btn(ecran, r, coul, texte, P_MSG)
        partie.rects_boutons[cle] = r
    return xc

def _barre_victoire(y_barre, cj):
    t = P_TITRE.render(partie.message, True, TEAL_CLAIR)
    ecran.blit(t, (18, y_barre + (H_BARRE - t.get_height()) // 2))

def _barre_selection(y_barre):
    t = P_MSG.render(partie.message, True, (185, 192, 205))
    ecran.blit(t, (18, y_barre + (H_BARRE - t.get_height()) // 2))

def _barre_attente(y_barre, ybtn, hbtn):
    lw_yn = 100
    if partie.jvj_devinette_auto:
        cj       = COUL_J1 if partie.joueur_actif == 1 else COUL_J2
        t        = P_TITRE.render(f"Joueur {partie.joueur_actif} :", True, cj)
        ecran.blit(t, (18, y_barre + (H_BARRE - t.get_height()) // 2))
        nom_prop = partie.question_jvj or ""
        tq       = P_TITRE.render(f"C'est  {nom_prop}  ?", True, JAUNE)
        ecran.blit(tq, (t.get_width() + 30, y_barre + (H_BARRE - tq.get_height()) // 2))
        xo = t.get_width() + tq.get_width() + 50
        xn = xo + lw_yn + 10
    else:
        adv = 2 if partie.joueur_actif == 1 else 1
        ca  = COUL_J2 if adv == 2 else COUL_J1
        t   = P_TITRE.render(f"Joueur {adv} répond :", True, ca)
        ecran.blit(t, (18, y_barre + (H_BARRE - t.get_height()) // 2))
        xo  = t.get_width() + 35
        xn  = xo + lw_yn + 10
        if partie.question_jvj:
            tq = P_MSG.render(f"« {label(partie.question_jvj)} »", True, JAUNE)
            ecran.blit(tq, (xn + lw_yn + 16, y_barre + (H_BARRE - tq.get_height()) // 2))
    ro = pygame.Rect(xo, ybtn, lw_yn, hbtn)
    rn = pygame.Rect(xn, ybtn, lw_yn, hbtn)
    btn(ecran, ro, TEAL_MOYEN, "OUI", P_YN)
    btn(ecran, rn, ROUGE,      "NON", P_YN)
    partie.rects_boutons["OUI"] = ro
    partie.rects_boutons["NON"] = rn

def _barre_tour(y_barre, ybtn, hbtn, cj, x_lim):
    tj = P_TITRE.render(f"Joueur {partie.joueur_actif}", True, cj)
    ecran.blit(tj, (18, y_barre + (H_BARRE - tj.get_height()) // 2))
    cmsg = ORANGE if partie.mode_deviner else (185, 192, 205)
    tm   = P_MSG.render(partie.message, True, cmsg)
    ecran.blit(tm, (tj.get_width() + 28, y_barre + (H_BARRE - tm.get_height()) // 2))
    cd    = ORANGE if partie.mode_deviner else TEAL_FONCE
    ld    = "🎯 Annuler" if partie.mode_deviner else "🎯 Deviner !"
    lw    = P_MSG.render(ld, True, (0, 0, 0)).get_width() + 20
    x_dev = x_lim - lw - 10
    r_dev = pygame.Rect(x_dev, ybtn, lw, hbtn)
    btn(ecran, r_dev, cd, ld, P_MSG)
    partie.rects_boutons["DEVINER"] = r_dev
    _stats_jvj(y_barre, x_dev)

def _stats_jvj(y_barre, x_max):
    a1  = nb_actifs(partie.elimines_j1)
    a2  = nb_actifs(partie.elimines_j2)
    tot = len(PERSONNAGES)
    t1  = P_MSG.render(f"J1 : {a1}/{tot}  ({partie.tours_j1} q)  Score : {partie.score_j1}", True, COUL_J1)
    t2  = P_MSG.render(f"J2 : {a2}/{tot}  ({partie.tours_j2} q)  Score : {partie.score_j2}", True, COUL_J2)
    x   = x_max - max(t1.get_width(), t2.get_width()) - 10
    ecran.blit(t1, (x, y_barre + 4))
    ecran.blit(t2, (x, y_barre + 4 + t1.get_height() + 2))

# ── Overlays ───────────────────────────────────────────────────────────
def dessiner_overlay_selection():
    if partie.mode != JVJ:
        return
    lf, hf        = ecran.get_size()
    en_transition = (not partie.phase_selection
                     and partie.perso_j1 is not None
                     and partie.perso_j2 is None)
    if partie.phase_selection:
        voile(110)
        cj   = COUL_J1 if partie.joueur_actif == 1 else COUL_J2
        cfnd = (6, 20, 50) if partie.joueur_actif == 1 else (6, 42, 16)
        pygame.draw.rect(ecran, cfnd, (0, 0, lf, 86))
        pygame.draw.rect(ecran, cj,   (0, 0, 6, 86))
        pygame.draw.circle(ecran, cj, (48, 43), 22)
        tn = P_GRAND.render(str(partie.joueur_actif), True, (255, 255, 255))
        ecran.blit(tn, (48 - tn.get_width() // 2, 43 - tn.get_height() // 2))
        centrer(P_GRAND.render(
            f"JOUEUR {partie.joueur_actif}  —  Clique sur TON personnage secret  (les autres ne regardent pas !)",
            True, cj), 24)
    elif en_transition:
        ecran.fill((8, 8, 14))
        pygame.draw.rect(ecran, ORANGE,          (0, 0, lf, 86))
        pygame.draw.rect(ecran, (255, 255, 255), (0, 0, 6,  86))
        centrer(P_GRAND.render("Joueur 1 a choisi !", True, (15, 15, 15)), 18)
        centrer(P_MSG.render("Joueur 2 : regarde ailleurs. Clic n'importe où quand tu es prêt.", True, (15, 15, 15)), 52)
        centrer(P_MENU.render("JOUEUR 2, DÉTOURNE LES YEUX !", True, (245, 65, 20)), hf // 2 - 38)

def dessiner_overlay_fin():
    if not partie.victoire and not partie.ordi_perdu and not partie.joueur_perdu:
        return
    lf, hf = ecran.get_size()
    voile(155)
    if partie.joueur_perdu:
        t1 = P_MENU.render("PERDU !", True, ROUGE)
        t2 = P_TITRE.render(f"Ton personnage était : {partie.perso_secret}", True, (255, 255, 255))
        t3 = P_MSG.render("L'ordi a gagné !   R = rejouer   |   Échap = menu", True, (200, 200, 200))
    elif partie.ordi_perdu:
        t1 = P_MENU.render("L'ORDI S'EST PLANTÉ !", True, ORANGE)
        t2 = P_TITRE.render(f"Ton personnage était : {partie.perso_secret}", True, (255, 255, 255))
        t3 = P_MSG.render("Tu as gagné !   R = rejouer   |   Échap = menu", True, (200, 200, 200))
    elif partie.mode == JVJ:
        t1 = P_MENU.render("FIN DE PARTIE !", True, TEAL_CLAIR)
        t2 = P_TITRE.render(partie.message, True, (255, 255, 255))
        t3 = P_MSG.render(f"Score  J1 : {partie.score_j1}   J2 : {partie.score_j2}   •   R = rejouer   |   Échap = menu", True, (200, 200, 200))
    else:
        t1 = P_MENU.render("VICTOIRE !", True, TEAL_CLAIR)
        t2 = P_TITRE.render(f"C'était {partie.perso_secret} !", True, (255, 255, 255))
        t3 = P_MSG.render("R = rejouer   |   Échap = menu", True, (200, 200, 200))
    centrer(t1, hf // 2 - 80)
    centrer(t2, hf // 2 + 10)
    centrer(t3, hf // 2 + 60)

# ── Menu principal ─────────────────────────────────────────────────────
def dessiner_menu():
    lf, hf = ecran.get_size()
    ecran.fill(FOND_MENU)
    partie.rects_menu.clear()
    centrer(P_MENU.render("QUI-EST-CE ?", True, (255, 255, 255)), 90)
    lw, lh = 480, 95
    xb     = lf // 2 - lw // 2
    for mode_id, texte, yb in [
        (NOUS, "Nous qui devinons",  hf // 2 - 185),
        (ORDI, "L'ordi devine",      hf // 2 - 40),
        (JVJ,  "Joueur VS Joueur",   hf // 2 + 105),
    ]:
        r = pygame.Rect(xb, yb, lw, lh)
        btn(ecran, r, BTN_MENU, texte, P_MENU)
        partie.rects_menu[mode_id] = r

# ── Frame complète ─────────────────────────────────────────────────────
def dessiner_frame():
    lf, hf = ecran.get_size()
    partie.rects_boutons.clear()
    if partie.mode == MENU:
        dessiner_menu()
        return
    dessiner_plateau()
    if partie.mode in (NOUS, ORDI):
        dessiner_panneau(hf - H_PANNEAU)
    elif partie.mode == JVJ:
        jeu_actif = (not partie.phase_selection
                     and partie.perso_j2 is not None
                     and not partie.victoire)
        if jeu_actif:
            dessiner_panneau(hf - H_PANNEAU - H_BARRE)
        dessiner_barre_jvj()
        dessiner_overlay_selection()
    dessiner_overlay_fin()

# ── Clics menu ─────────────────────────────────────────────────────────
def clic_menu(pos):
    for mode_id, rect in partie.rects_menu.items():
        if rect.collidepoint(pos):
            if   mode_id == NOUS: init_nous()
            elif mode_id == ORDI: init_ordi()
            elif mode_id == JVJ:  init_jvj()

# ── Clics jeu ──────────────────────────────────────────────────────────
def clic_jeu(pos):
    continuer = True
    if _en_transition_j1_j2():
        _demarrer_selection_j2()
    elif partie.attente_reveal:
        _clic_reveal(pos)
    else:
        resultat = _clic_boutons(pos)
        if resultat is False:
            continuer = False
        elif resultat is None:
            _clic_cartes(pos)
    return continuer

def _en_transition_j1_j2():
    return (partie.mode == JVJ
            and not partie.phase_selection
            and partie.perso_j1 is not None
            and partie.perso_j2 is None)

def _demarrer_selection_j2():
    partie.joueur_actif    = 2
    partie.phase_selection = True
    partie.message         = "Joueur 2 : clique sur TON personnage secret !"

def _clic_reveal(pos):
    for nom, rect in partie.rects_cartes.items():
        if rect.collidepoint(pos):
            if   partie.mode == ORDI: ordi_s_est_trompe(nom)
            elif partie.mode == NOUS: joueur_s_est_trompe(nom)

def _clic_boutons(pos):
    resultat = None
    for cle, rect in list(partie.rects_boutons.items()):
        if rect.collidepoint(pos):
            if   cle == "RESET":   reinit()
            elif cle == "QUITTER": resultat = False
            elif cle == "PERDU":   _action_perdu()
            elif cle == "DEVINER": _basculer_deviner()
            elif cle == "OUI":     _gerer_reponse("oui")
            elif cle == "NON":     _gerer_reponse("non")
            else:                  _clic_question(cle)
            if resultat is None:
                resultat = True
    return resultat

def _action_perdu():
    if partie.mode == NOUS:
        partie.attente_reveal = True
        partie.en_attente     = False
        partie.message        = "Clique sur le personnage que l'ordi avait choisi !"
    elif partie.mode == ORDI:
        if partie.nb_questions < 1:
            partie.message = "Attends au moins une question avant de déclarer l'ordi trompé !"
        else:
            partie.attente_reveal = True
            partie.en_attente     = False
            partie.message        = "Clique sur TON vrai personnage pour le révéler !"

def _basculer_deviner():
    partie.mode_deviner = not partie.mode_deviner
    partie.message = ("Clique sur la carte du personnage à deviner !"
                      if partie.mode_deviner
                      else "Devine annulé. Pose une question ou clique « Deviner ».")

def _gerer_reponse(rep):
    if partie.mode == ORDI and partie.en_attente:
        if partie.en_confirmation: confirmation(rep == "oui")
        else:                      reponse_joueur(rep)
    elif partie.mode == JVJ and partie.en_attente:
        if partie.jvj_devinette_auto: jvj_confirmer_devinette(rep == "oui")
        else:                         jvj_reponse_adversaire(rep)

def _clic_question(question):
    if partie.mode == NOUS and not partie.victoire and not partie.joueur_perdu:
        appliquer_question(question)
    elif partie.mode == JVJ and not partie.victoire and not partie.en_attente:
        jvj_poser_question(question)

def _clic_cartes(pos):
    clique = False
    for nom, rect in partie.rects_cartes.items():
        if rect.collidepoint(pos):
            clique = True
            if partie.mode == NOUS and partie.attente_reveal:
                joueur_s_est_trompe(nom)
            elif partie.mode == JVJ:
                if   partie.phase_selection: jvj_choisir_perso(nom)
                elif partie.mode_deviner:    jvj_deviner(nom)
    if not clique and partie.mode == JVJ and partie.mode_deviner:
        partie.mode_deviner = False
        partie.message = "Devine annulé. Pose une question ou clique « Deviner »."

# ── Clavier ────────────────────────────────────────────────────────────
def gerer_touche(touche):
    continuer = True
    if touche == pygame.K_ESCAPE:
        if partie.mode == MENU:
            continuer = False
        else:
            partie.mode     = MENU
            partie.score_j1 = 0
            partie.score_j2 = 0
    elif touche == pygame.K_r and partie.mode != MENU:
        reinit()
    elif partie.mode == ORDI and partie.en_attente:
        if   touche == pygame.K_o: _gerer_reponse("oui")
        elif touche == pygame.K_n: _gerer_reponse("non")
    return continuer

# ── Boucle principale ──────────────────────────────────────────────────
def _ordi_peut_jouer():
    return (partie.mode == ORDI
            and not partie.en_attente
            and not partie.en_confirmation
            and not partie.victoire
            and not partie.ordi_perdu
            and not partie.attente_reveal
            and len(partie.candidats) > 1)

def boucle_principale():
    en_cours = True
    while en_cours:
        horloge.tick(FPS)
        for ev in pygame.event.get():
            if   ev.type == pygame.QUIT:
                en_cours = False
            elif ev.type == pygame.KEYDOWN:
                if not gerer_touche(ev.key):
                    en_cours = False
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                if   partie.mode == MENU:  clic_menu(ev.pos)
                elif not clic_jeu(ev.pos): en_cours = False
            elif ev.type == pygame.VIDEORESIZE:
                partie.cache_images.clear()
        if _ordi_peut_jouer():
            if pygame.time.get_ticks() - partie.t_derniere_q >= DELAI_ORDI_MS:
                ordi_pose_question()
        dessiner_frame()
        pygame.display.flip()
    pygame.quit()

if __name__ == "__main__":
    boucle_principale()