"""Remplit la base avec des pros et des créations d'exemple (images dessinées avec Pillow).

    python manage.py seed_demo          # ajoute les exemples
    python manage.py seed_demo --reset  # supprime les exemples
"""

import math
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image, ImageDraw, ImageFont

from accounts.models import City, ProProfile, User
from creations.models import Creation

DEMO_PASSWORD = "nyanga-demo-2026"

PROS = [
    ("237655500101", "Atelier Mbarga", "couture", "yaounde", "Bastos", 9, "Robes de soirée, tenues de dot, kaba brodés, uniformes de cortège.", "7 à 14 jours"),
    ("237655500102", "Clarisse Nails Studio", "ongles", "yaounde", "Mvog-Mbi", 5, "Gel, capsules, semi-permanent. Déplacement à domicile possible.", "Rendez-vous sous 2 jours"),
    ("237655500103", "Lash by Ornella", "cils", "yaounde", "Biyem-Assi", 4, "Cil à cil, volume russe, rehaussement. Remplissage toutes les 3 semaines.", "Rendez-vous sous 3 jours"),
    ("237655500104", "Brows Essos", "sourcils", "yaounde", "Essos", 6, "Microblading, shading, combo. Retouche incluse à 6 semaines.", "Rendez-vous sous 1 semaine"),
    ("237655500105", "Karité d'Or", "cosmetique", "yaounde", "Mokolo", 7, "Beurres et huiles artisanaux. Livraison en ville, expédition vers les autres villes.", "Livraison 24 h à Yaoundé"),
    ("237655500106", "Maison Ngo Bilong", "couture", "yaounde", "Omnisport", 12, "Kaba, robes en pagne, tenues assorties pour mariages et dots.", "7 jours"),
    ("237655500107", "Ongles d'Ébène", "ongles", "douala", "Bonapriso", 3, "French, babyboomer, nail art sur demande.", "Rendez-vous sous 1 jour"),
    ("2250755500108", "Studio Awa Beauté", "cils", "abidjan", "Cocody", 5, "Effet wispy, volume mixte, cils pour mariées.", "Rendez-vous sous 4 jours"),
    ("221775550109", "Teranga Brows", "sourcils", "dakar", "Almadies", 8, "Shading poudré, correction de sourcils anciens.", "Rendez-vous sous 2 semaines"),
    ("24106555010", "Belle Peau Naturelle", "cosmetique", "libreville", "Louis", 4, "Sérums et huiles aux plantes locales.", "Expédition sous 3 jours"),
    ("237655500111", "Couture Akwa", "couture", "douala", "Akwa", 10, "Robes de soirée longues, retouches express.", "12 jours"),
]

# (pro, titre, description, prix, délai, variante, hauteur, étiquette)
CREATIONS = [
    (0, "Robe sirène en wax bleu nuit", "Coupe ajustée, bas évasé, doublure satin. Sur mesure après prise de mesures à l’atelier.", 45000, "10 jours", 0, 920, ""),
    (1, "Gel amande nude, pointes dorées", "Pose gel sur ongles naturels, forme amande, finition brillante.", 12000, "Rendez-vous sous 2 jours", 2, 760, ""),
    (2, "Pose volume russe", "Bouquets de 4 à 6 cils pour un regard dense. Durée de pose : 2 h 30.", 25000, "Rendez-vous sous 3 jours", 0, 720, ""),
    (4, "Beurre de karité fouetté vanille", "Pot de 250 g, karité brut fouetté avec huile de coco et vanille.", 3500, "Livraison 24 h à Yaoundé", 0, 800, "KARITÉ"),
    (5, "Kaba brodé pour la dot", "Kaba ample en pagne, broderie au col et aux manches. Tailles du S au 3XL.", 30000, "7 jours", 1, 860, ""),
    (3, "Microblading poil à poil", "Dessin préalable au fil, pigments adaptés aux peaux foncées. Retouche incluse.", 50000, "Rendez-vous sous 1 semaine", 0, 680, ""),
    (1, "Capsules longues fuchsia", "Capsules forme ballerine, vernis gel fuchsia, une touche dorée sur l’annulaire.", 15000, "Rendez-vous sous 2 jours", 0, 840, ""),
    (0, "Robe trapèze pagne, ceinture fuchsia", "Robe courte en pagne, ceinture contrastée. Idéale pour les sorties.", 25000, "5 jours", 2, 880, ""),
    (2, "Cil à cil effet naturel", "Une extension par cil naturel, longueur sur mesure.", 15000, "Rendez-vous sous 3 jours", 1, 660, ""),
    (4, "Huile de coco vierge", "Pressée à froid, flacon pompe de 200 ml. Cheveux, peau, massage.", 2500, "Livraison 24 h à Yaoundé", 1, 840, "COCO"),
    (3, "Shading poudré ombré", "Effet maquillé léger, plus intense en queue de sourcil.", 45000, "Rendez-vous sous 1 semaine", 1, 740, ""),
    (5, "Tenues de cortège assorties", "Lot de 6 robes dans le même pagne, coupes au choix de chaque demoiselle.", 120000, "14 jours", 3, 900, ""),
    (1, "Semi-permanent motifs pagne", "Nail art inspiré des motifs wax, tenue 3 semaines.", 8000, "Rendez-vous sous 2 jours", 3, 720, ""),
    (4, "Coffret soins cheveux crépus", "Beurre, huile de moringa et masque. Idéal en cadeau.", 15000, "Livraison 24 h à Yaoundé", 2, 760, "MORINGA"),
    (10, "Robe de soirée longue fendue", "Crêpe fluide, fente côté gauche, dos nu.", 60000, "12 jours", 1, 920, ""),
    (6, "French rouge baiser", "French manucure revisitée, bord rouge, forme carrée.", 10000, "Rendez-vous sous 1 jour", 1, 780, ""),
    (7, "Effet mascara wispy", "Pointes plus longues réparties pour un effet duveteux.", 20000, "Rendez-vous sous 4 jours", 2, 700, ""),
    (8, "Combo microblading + shading", "Poils dessinés à l’avant, ombré à l’arrière.", 60000, "Rendez-vous sous 2 semaines", 2, 720, ""),
    (9, "Sérum éclat à l’hibiscus", "Flacon de 30 ml, hibiscus et huile de baobab.", 7000, "Expédition sous 3 jours", 3, 820, "HIBISCUS"),
]

SKIN = ["#8a5a3c", "#6e432b", "#a8714d", "#5a3522"]
PAL = {
    "couture": [("#f6d6c8", "#1d3a8a", "#f2b84b", "#c8175d"), ("#d9efe6", "#c8175d", "#2b1511", "#f2b84b"),
                ("#fbe7a1", "#0f6b5c", "#e4572e", "#fff4dc"), ("#f3d9e4", "#e4572e", "#1d3a8a", "#f2b84b")],
    "ongles": [("#fbd3e0", "#c8175d", "#f2b84b", "#fff"), ("#f6e6d8", "#b3131b", "#fff", "#2b1511"),
               ("#efe2d4", "#d9a98c", "#f2b84b", "#fff"), ("#d9efe6", "#1d3a8a", "#f2b84b", "#c8175d")],
    "cils": [("#a8714d", "#c8175d"), ("#8a5a3c", "#d9a98c"), ("#6e432b", "#f2b84b"), ("#9a6343", "#1d3a8a")],
    "sourcils": [("#a8714d", "#2b1511", "#f2b84b"), ("#8a5a3c", "#3d2216", "#c8175d"),
                 ("#6e432b", "#1c0f0a", "#f2b84b"), ("#9a6343", "#2b1511", "#ffffff")],
    "cosmetique": [("#f6e6c8", "#f2b84b", "#2b1511", "#c8175d"), ("#d9efe6", "#ffffff", "#0f6b5c", "#f2b84b"),
                   ("#f3d9e4", "#0f6b5c", "#f2b84b", "#2b1511"), ("#fbd3e0", "#c8175d", "#2b1511", "#f2b84b")],
}


def bez(p0, p1, p2, t):
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2


def curve(a, ctrl, b, n=40):
    return [(bez(a[0], ctrl[0], b[0], i / n), bez(a[1], ctrl[1], b[1], i / n)) for i in range(n + 1)]


def draw_art(cat, v, h, label=""):
    w = 600
    pal = PAL[cat][v % 4]
    im = Image.new("RGB", (w, h), pal[0])
    d = ImageDraw.Draw(im, "RGBA")  # RGBA : les couleurs semi-transparentes se mélangent au fond
    if cat == "couture":
        hem = h - 90
        d.ellipse((60, hem + 10, 540, hem + 60), fill="#00000018")
        d.arc((300, 30, 352, 86), 180, 450, fill="#5b3a2c", width=10)
        d.line([(172, 172), (300, 116), (428, 172)], fill="#5b3a2c", width=12, joint="curve")
        body = [(220, 164), (380, 164), (400, 256), (368, 336), (232, 336), (200, 256)]
        skirt = [(232, 336), (368, 336), (488, hem), (112, hem)] if v % 2 else \
                [(232, 336), (368, 336), (344, hem - 140)] + curve((344, hem - 140), (440, hem - 30), (460, hem)) + \
                curve((140, hem), (160, hem - 30), (256, hem - 140))
        mask = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(mask)
        md.polygon(body, fill=255)
        md.polygon(skirt, fill=255)
        pat = Image.new("RGB", (w, h), pal[1])
        pd = ImageDraw.Draw(pat)
        for y in range(0, h, 80):
            for x in range(0, w + 80, 80):
                pd.ellipse((x - 22, y - 22, x + 22, y + 22), outline=pal[2], width=8)
                pd.ellipse((x - 8, y - 8, x + 8, y + 8), fill=pal[3])
                pd.ellipse((x + 26, y + 26, x + 54, y + 54), fill=pal[3])
        im.paste(pat, (0, 0), mask)
        shade = Image.new("L", (w, h), 0)
        ImageDraw.Draw(shade).rectangle((300, 0, w, h), fill=50)
        im.paste((0, 0, 0), (0, 0), Image.composite(shade, Image.new("L", (w, h), 0), mask))
        d.rounded_rectangle((226, 320, 374, 346), 8, fill=pal[3])
    elif cat == "ongles":
        sk = SKIN[v % 4]
        d.rounded_rectangle((110, int(h * .6), 490, h + 120), 120, fill=sk)
        for i, (x, top) in enumerate([(140, .34), (220, .22), (304, .24), (388, .36)]):
            y = int(h * top)
            d.rounded_rectangle((x, y, x + 72, h), 36, fill=sk)
            nail = pal[2] if i == 2 else pal[1]
            d.rounded_rectangle((x + 10, y - 50, x + 62, y + 88), 26, fill=nail)
            d.line([(x + 22, y + 66), (x + 24, y - 20)], fill="#ffffff70", width=6)
            if i == 2:
                d.ellipse((x + 26, y - 6, x + 46, y + 14), fill=pal[3])
        d.rounded_rectangle((40, int(h * .62), 120, h), 40, fill=sk)
        d.rounded_rectangle((50, int(h * .62) - 40, 110, int(h * .62) + 70), 28, fill=pal[1])
    elif cat == "cils":
        y = int(h * .6)
        d.ellipse((40, y - 200, 560, y + 20), fill=pal[1] + "55")
        d.line(curve((80, y - 250), (300, y - 360), (524, y - 222)), fill="#1c0f0a", width=28, joint="curve")
        eye = curve((100, y), (300, y - 168), (500, y)) + curve((500, y), (300, y + 116), (100, y))
        d.polygon(eye, fill="#f7f1ec")
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).polygon(eye, fill=255)
        iris = Image.new("RGB", (w, h), "#f7f1ec")
        idr = ImageDraw.Draw(iris)
        idr.ellipse((224, y - 84, 376, y + 68), fill="#4a2a1a")
        idr.ellipse((268, y - 40, 332, y + 24), fill="#0d0605")
        idr.ellipse((316, y - 50, 342, y - 24), fill="#ffffff")
        im.paste(iris, (0, 0), mask)
        n = 22 if v == 1 else 34
        for i in range(n):
            t = .06 + .9 * i / (n - 1)
            x, yy = bez(100, 300, 500, t), bez(y, y - 168, y, t)
            tx, ty = 2 * (1 - t) * 200 + 2 * t * 200, 2 * (1 - t) * (-168) + 2 * t * 168
            m = math.hypot(tx, ty)
            nx, ny, ux, uy = ty / m, -tx / m, tx / m, ty / m
            ln = (60 if i % 3 == 0 else 104) if v == 2 else (48 + 68 * t)
            ln *= .8 if v == 1 else 1
            d.line(curve((x, yy), (x + nx * ln * .7, yy + ny * ln * .7), (x + nx * ln + ux * ln * .45, yy + ny * ln + uy * ln * .45), 8),
                   fill="#120a08", width=5 if v == 0 else 4)
        d.line(curve((100, y), (300, y - 168), (500, y)), fill="#120a08", width=12, joint="curve")
    elif cat == "sourcils":
        y = int(h * .42)
        if v:
            d.polygon(curve((116, y + 40), (340, y - 80), (516, y + 20)) + curve((516, y + 20), (380, y - 16), (124, y + 80)),
                      fill=pal[1] + ("8c" if v == 1 else "59"))
        for x in (300, 420):
            for yy in range(y - 140, y + 120, 24):
                d.line([(x, yy), (x, yy + 12)], fill=pal[2], width=3)
        if v != 1:
            lim = .55 if v == 2 else 1
            for i in range(44):
                t = i / 43
                if t > lim:
                    break
                x, yy = bez(124, 340, 512, t), bez(y + 80, y - 28, y + 24, t)
                a = math.radians(-80 + 72 * t)
                ln = 68 - 28 * t + (i % 2) * 10
                d.line(curve((x, yy), (x + math.cos(a) * ln * .5 + 8, yy + math.sin(a) * ln * .5), (x + math.cos(a) * ln, yy + math.sin(a) * ln), 6),
                       fill=pal[1], width=4)
        e = int(h * .74)
        d.line(curve((140, e), (300, e + 72), (464, e)), fill="#1c0f0a", width=12, joint="curve")
        for i in range(12):
            x = 172 + i * 25
            yy = e + 32 + math.sin(i / 11 * math.pi) * 24
            d.line([(x, yy), (x + 6, yy + 26), (x + 12 + i, yy + 40)], fill="#1c0f0a", width=4, joint="curve")
    else:
        g = h - 110
        font = ImageFont.load_default(size=24)
        d.ellipse((20, g - 10, 580, g + 46), fill="#00000018")
        d.rectangle((332, g - 472, 372, g - 392), fill=pal[2])
        d.rounded_rectangle((372, g - 464, 440, g - 444), 8, fill=pal[2])
        d.rectangle((380, g - 400, 452, g - 352), fill=pal[2])
        d.rounded_rectangle((336, g - 360, 496, g), 48, fill=pal[3])
        d.rounded_rectangle((452, g - 344, 484, g - 16), 16, fill="#0000001f")
        d.rounded_rectangle((364, g - 220, 468, g - 108), 12, fill="#ffffff")
        d.text((416, g - 164), label, font=font, fill="#2b1511", anchor="mm")
        d.rounded_rectangle((80, g - 224, 316, g), 32, fill=pal[1], outline="#00000014", width=2)
        d.rounded_rectangle((264, g - 208, 300, g - 12), 16, fill="#0000001a")
        d.rounded_rectangle((68, g - 280, 328, g - 212), 20, fill=pal[2])
        d.rounded_rectangle((112, g - 168, 284, g - 72), 12, fill="#ffffff")
        d.text((198, g - 120), label, font=font, fill="#2b1511", anchor="mm")
        d.ellipse((36, g - 36, 84, g + 12), fill="#7a4a2a")
        d.ellipse((520, g - 28, 560, g + 12), fill="#7a4a2a")
    buf = BytesIO()
    im.save(buf, "JPEG", quality=85)
    return buf.getvalue(), w, h


class Command(BaseCommand):
    help = "Ajoute (ou supprime avec --reset) des pros et créations d'exemple."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Supprime les comptes d'exemple.")

    @transaction.atomic
    def handle(self, *args, reset=False, **opts):
        phones = [p[0] for p in PROS]
        if reset:
            for c in Creation.objects.filter(pro__user__username__in=phones):
                c.delete()  # supprime aussi les fichiers images
            n, _ = User.objects.filter(username__in=phones).delete()
            self.stdout.write(self.style.SUCCESS(f"Exemples supprimés ({n} objets)."))
            return
        if User.objects.filter(username__in=phones).exists():
            self.stdout.write("Les exemples sont déjà présents. Utilisez --reset pour les supprimer.")
            return

        cities = {c.slug: c for c in City.objects.all()}
        pros = []
        for phone, name, prof, city, district, exp, refs, delay in PROS:
            user = User.objects.create_user(username=phone, password=DEMO_PASSWORD, first_name=name.split()[0])
            pros.append(ProProfile.objects.create(
                user=user, business_name=name, profession=prof, city=cities[city], district=district,
                whatsapp=phone, experience_years=exp, references=refs, default_delay=delay,
            ))
        for idx, title, desc, price, delay, v, h, label in reversed(CREATIONS):
            pro = pros[idx]
            data, w, hh = draw_art(pro.profession, v, h, label)
            c = Creation(pro=pro, title=title, description=desc, price_from=price, delay=delay,
                         image_width=w, image_height=hh)
            c.image.save("demo.jpg", ContentFile(data), save=False)
            c.save()
        self.stdout.write(self.style.SUCCESS(
            f"{len(pros)} pros et {len(CREATIONS)} créations d'exemple ajoutées. "
            f"Connexion d'une pro d'exemple : 655500101 / {DEMO_PASSWORD}"
        ))
