"""Net maaş ve ek ders hesabı ("Maaş ve Ek Ders Hesaplayıcı 2027" dosyasından taşındı).

Vergi yıl boyunca biriktiği için bir ayın sonucu önceki ayların saatlerine de bağlıdır.
"""
ORANLAR = [.15, .20, .27, .35, .40]
DAMGA = 0.00759
DILIM_2026, ASGARI_2026 = [190000, 400000, 1500000, 5300000], 33030
DILIM_2027, ASGARI_2027 = [240000, 500000, 1900000, 6700000], 42966
SAAT_UCRETI = 220.57  # 2026, zamsız brüt
UZMAN_FARKI = 7483.68  # 2026, zamsız brüt; Mart 2027'den itibaren

# matrah / net_vergili / damga: Kasım 2026 bordrosu; birikmis: Kasım sonu vergi matrahı toplamı.
KISILER = {
    "ben": {"matrah": 23546.53, "net_vergili": 76137.22, "damga": 608.07, "birikmis": 408630.19},
    "es": {"matrah": 23445.50, "net_vergili": 75248.43, "damga": 622.73, "birikmis": 373963.12},
}
# Dersin yapıldığı aya göre tahmini saatler; uygulamada girilen saat bunların yerine geçer.
VARSAYILAN_SAAT = {
    "ben": dict(zip(["2026-11", "2026-12"] + [f"2027-{m:02d}" for m in range(1, 13)],
                    [72, 86, 76, 72, 62, 90, 61, 72, 90, 72, 72, 90, 72, 90])),
    "es": dict(zip(["2026-11", "2026-12"] + [f"2027-{m:02d}" for m in range(1, 13)],
                   [78, 98, 70, 63, 78, 105, 73, 84, 15, 0, 57, 105, 78, 105])),
}
VARSAYILAN_AYAR = {"ocak": 8.25, "temmuz": 0.0, "uzman": False}


def _vergi(matrah, dilimler):
    toplam, alt = 0.0, 0
    for oran, ust in zip(ORANLAR, [*dilimler, float("inf")]):
        if matrah > alt:
            toplam += (min(matrah, ust) - alt) * oran
        alt = ust
    return toplam


def _ek_ders(saat, ucret):
    brut = saat * ucret
    return brut, brut, brut * DAMGA


def _netler(odemeler, birikmis, dilimler, gv_istisna, dv_istisna):
    """Bir ayda sırayla yatan (matrah, net+vergi, damga) ödemelerinin netleri."""
    netler = []
    for matrah, net_vergili, damga in odemeler:
        gelir_v = _vergi(birikmis + matrah, dilimler) - _vergi(birikmis, dilimler)
        gv_dusen, dv_dusen = min(gelir_v, gv_istisna), min(damga, dv_istisna)
        gv_istisna -= gv_dusen
        dv_istisna -= dv_dusen
        birikmis += matrah
        netler.append(net_vergili - (gelir_v - gv_dusen) - (damga - dv_dusen))
    return netler, birikmis


def hesapla(kisi, ayar=None, saatler=None, brutler=None):
    """{"2027-02": {"maas", "ek_ders", "ders_ayi", "saat", "ucret", "brutler"}, ...}

    brutler: {"2027-02": [7100, ...]} o ay yatan, vergisi kesilmemiş diğer gelirler (sınav görevi gibi);
    sonuçta aynı sırayla netleri döner. Vergide ayın en son ödemesi sayılırlar.

    Ek ders, yapıldığı aydan sonraki ayın geliridir.
    """
    k = KISILER[kisi]
    ayar = {**VARSAYILAN_AYAR, **(ayar or {})}
    ek_gelir = {ay: [_ek_ders(1, brut) for brut in liste] for ay, liste in (brutler or {}).items()}
    saat = {**VARSAYILAN_SAAT[kisi], **(saatler or {})}
    zam1 = 1 + float(ayar["ocak"]) / 100
    zam2 = zam1 * (1 + float(ayar["temmuz"]) / 100)

    def maas(zam, uzman=False):
        fark = UZMAN_FARKI * zam if uzman else 0
        return k["matrah"] * zam, k["net_vergili"] * zam + fark, k["damga"] * zam + fark * DAMGA

    # Aralık 2026: aralık ek dersi yıl sonunda yatar, Ocak bütçesinin geliridir.
    asgari = ASGARI_2026 * .85
    aralik, _ = _netler(
        [_ek_ders(saat["2026-11"], SAAT_UCRETI), maas(1), _ek_ders(saat["2026-12"], SAAT_UCRETI),
         *ek_gelir.get("2027-01", [])],
        k["birikmis"], DILIM_2026,
        _vergi(12 * asgari, DILIM_2026) - _vergi(11 * asgari, DILIM_2026), ASGARI_2026 * DAMGA)
    sonuc, birikmis, asgari = {}, 0.0, ASGARI_2027 * .85
    for ay in range(1, 13):
        ders_ayi = f"2027-{ay - 1:02d}" if ay > 1 else "2026-12"
        ucret = SAAT_UCRETI * (zam1 if ay <= 7 else zam2) if ay > 1 else SAAT_UCRETI
        uzman = bool(ayar["uzman"]) and ay >= 3
        bu_maas = maas(zam1 if ay <= 6 else zam2, uzman)
        odemeler = [bu_maas] if ay == 1 else [_ek_ders(saat[ders_ayi], ucret), bu_maas]
        if ay in (1, 7):  # 14 günlük zam farkı
            eski = maas(1) if ay == 1 else maas(zam1, uzman)
            odemeler.append(tuple((y - e) * 14 / 30 for y, e in zip(bu_maas, eski)))
        sabit = len(odemeler)
        if ay > 1:
            odemeler += ek_gelir.get(f"2027-{ay:02d}", [])
        netler, birikmis = _netler(
            odemeler, birikmis, DILIM_2027,
            _vergi(ay * asgari, DILIM_2027) - _vergi((ay - 1) * asgari, DILIM_2027), ASGARI_2027 * DAMGA)
        ek_net = aralik[3:] if ay == 1 else netler[sabit:]
        netler = netler[:sabit]
        ek_ders = aralik[2] if ay == 1 else netler.pop(0)
        sonuc[f"2027-{ay:02d}"] = {"maas": round(sum(netler), 2), "ek_ders": round(ek_ders, 2),
                                   "ders_ayi": ders_ayi, "saat": saat[ders_ayi], "ucret": ucret,
                                   "brutler": [round(net, 2) for net in ek_net]}
    return sonuc
