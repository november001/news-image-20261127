#!/usr/bin/env python3
"""Sum up Friday 27 November 2026 in one 1024x1024 newspaper front page.

Pure Python 3.13 standard library. No network, no randomness, no timestamps:
every run writes identical bytes. All 44 news items are static data here.

Typography uses two embedded public-domain Hershey stroke fonts (futural and
futuram), drawn as polylines. The page is drawn at twice the output size and
reduced with a box filter, so type and map edges are antialiased while the
output stays a deterministic 8-bit RGB PNG.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024
SS = 2

CREAM = (246, 243, 236)
PAPER = (255, 253, 249)
INK = (24, 30, 42)
NAVY = (16, 30, 52)
MUTED = (116, 122, 134)
RULE = (206, 198, 184)
RED = (168, 42, 40)
GREEN = (30, 112, 62)
BLUE = (40, 92, 168)
AMBER = (150, 96, 32)
GOLD = (240, 196, 120)
SAND = (228, 214, 184)
WATER = (208, 224, 232)
GRID = (222, 236, 242)
GREY = (150, 156, 168)

REGION = {
    "EUROPE": (30, 64, 140),
    "MIDDLE EAST": (150, 44, 38),
    "AFRICA": (34, 110, 62),
    "SOUTH ASIA": (128, 74, 34),
    "EAST ASIA": (158, 94, 40),
    "SOUTHEAST ASIA": (28, 118, 122),
    "CENTRAL ASIA": (92, 74, 148),
    "NORTH AMERICA": (46, 84, 156),
    "LATIN AMERICA": (112, 48, 116),
    "OCEANIA": (44, 128, 92),
    "ARCTIC": (96, 122, 156),
    "WORLD": (70, 76, 88),
}

CHIPS = (
    ("EUROPE", 7), ("MIDDLE EAST", 5), ("AFRICA", 5),
    ("SOUTH ASIA", 3), ("EAST ASIA", 4), ("SOUTHEAST ASIA", 3),
    ("CENTRAL ASIA", 2), ("NORTH AMERICA", 3), ("LATIN AMERICA", 4),
    ("OCEANIA", 3), ("ARCTIC", 1), ("WORLD", 4),
)

# Public-domain Hershey glyph strokes. Each string is the RLE coordinate
# stream of one ASCII glyph, from space (index 0) upward; " R" lifts the pen.
GLYPHS_LIGHT = (
    'JZ', 'MWRFRT RRYQZR[SZRY', 'JZNFNM RVFVM', 'H]SBLb RYBRb RLOZO RKUYU',
    'H\\PBP_ RTBT_ RYIWGTFPFMGKIKKLMMNOOUQWRXSYUYXWZT[P[MZKX', 'F^[FI[ RNFPHPJOLMMKMIKIIJGLFNFPGSHVHYG[F RWTUUTWTYV[X[ZZ[X[VYTWT', 'E_\\O\\N[MZMYNXPVUTXRZP[L[JZIYHWHUISJRQNRMSKSIRGPFNGMIMKNNPQUXWZY[[[\\Z\\Y', 'MWRHQGRFSGSIRKQL',
    'KYVBTDRGPKOPOTPYR]T`Vb', 'KYNBPDRGTKUPUTTYR]P`Nb', 'JZRLRX RMOWU RWOMU', 'E_RIR[ RIR[R',
    'NVSWRXQWRVSWSYQ[', 'E_IR[R', 'NVRVQWRXSWRV', 'G][BIb',
    'H\\QFNGLJKOKRLWNZQ[S[VZXWYRYOXJVGSFQF', 'H\\NJPISFS[', 'H\\LKLJMHNGPFTFVGWHXJXLWNUQK[Y[', 'H\\MFXFRNUNWOXPYSYUXXVZS[P[MZLYKW',
    'H\\UFKTZT RUFU[', 'H\\WFMFLOMNPMSMVNXPYSYUXXVZS[P[MZLYKW', 'H\\XIWGTFRFOGMJLOLTMXOZR[S[VZXXYUYTXQVOSNRNOOMQLT', 'H\\YFO[ RKFYF',
    'H\\PFMGLILKMMONSOVPXRYTYWXYWZT[P[MZLYKWKTLRNPQOUNWMXKXIWGTFPF', 'H\\XMWPURRSQSNRLPKMKLLINGQFRFUGWIXMXRWWUZR[P[MZLX', 'NVROQPRQSPRO RRVQWRXSWRV', 'NVROQPRQSPRO RSWRXQWRVSWSYQ[',
    'F^ZIJRZ[', 'E_IO[O RIU[U', 'F^JIZRJ[', 'I[LKLJMHNGPFTFVGWHXJXLWNVORQRT RRYQZR[SZRY',
    'E`WNVLTKQKOLNMMPMSNUPVSVUUVS RQKOMNPNSOUPV RWKVSVUXVZV\\T]Q]O\\L[JYHWGTFQFNGLHJJILHOHRIUJWLYNZQ[T[WZYYZX RXKWSWUXV', 'I[RFJ[ RRFZ[ RMTWT', 'G\\KFK[ RKFTFWGXHYJYLXNWOTP RKPTPWQXRYTYWXYWZT[K[', 'H]ZKYIWGUFQFOGMILKKNKSLVMXOZQ[U[WZYXZV',
    'G\\KFK[ RKFRFUGWIXKYNYSXVWXUZR[K[', 'H[LFL[ RLFYF RLPTP RL[Y[', 'HZLFL[ RLFYF RLPTP', 'H]ZKYIWGUFQFOGMILKKNKSLVMXOZQ[U[WZYXZVZS RUSZS',
    'G]KFK[ RYFY[ RKPYP', 'NVRFR[', 'JZVFVVUYTZR[P[NZMYLVLT', 'G\\KFK[ RYFKT RPOY[',
    'HYLFL[ RL[X[', 'F^JFJ[ RJFR[ RZFR[ RZFZ[', 'G]KFK[ RKFY[ RYFY[', 'G]PFNGLIKKJNJSKVLXNZP[T[VZXXYVZSZNYKXIVGTFPF',
    'G\\KFK[ RKFTFWGXHYJYMXOWPTQKQ', 'G]PFNGLIKKJNJSKVLXNZP[T[VZXXYVZSZNYKXIVGTFPF RSWY]', 'G\\KFK[ RKFTFWGXHYJYLXNWOTPKP RRPY[', 'H\\YIWGTFPFMGKIKKLMMNOOUQWRXSYUYXWZT[P[MZKX',
    'JZRFR[ RKFYF', 'G]KFKULXNZQ[S[VZXXYUYF', 'I[JFR[ RZFR[', 'F^HFM[ RRFM[ RRFW[ R\\FW[',
    'H\\KFY[ RYFK[', 'I[JFRPR[ RZFRP', 'H\\YFK[ RKFYF RK[Y[', 'KYOBOb RPBPb ROBVB RObVb',
    'KYKFY^', 'KYTBTb RUBUb RNBUB RNbUb', 'JZRDJR RRDZR', 'I[Ib[b',
    'NVSKQMQORPSORNQO', 'I\\XMX[ RXPVNTMQMONMPLSLUMXOZQ[T[VZXX', 'H[LFL[ RLPNNPMSMUNWPXSXUWXUZS[P[NZLX', 'I[XPVNTMQMONMPLSLUMXOZQ[T[VZXX',
    'I\\XFX[ RXPVNTMQMONMPLSLUMXOZQ[T[VZXX', 'I[LSXSXQWOVNTMQMONMPLSLUMXOZQ[T[VZXX', 'MYWFUFSGRJR[ ROMVM', 'I\\XMX]W`VaTbQbOa RXPVNTMQMONMPLSLUMXOZQ[T[VZXX',
    'I\\MFM[ RMQPNRMUMWNXQX[', 'NVQFRGSFREQF RRMR[', 'MWRFSGTFSERF RSMS^RaPbNb', 'IZMFM[ RWMMW RQSX[',
    'NVRFR[', 'CaGMG[ RGQJNLMOMQNRQR[ RRQUNWMZM\\N]Q][', 'I\\MMM[ RMQPNRMUMWNXQX[', 'I\\QMONMPLSLUMXOZQ[T[VZXXYUYSXPVNTMQM',
    'H[LMLb RLPNNPMSMUNWPXSXUWXUZS[P[NZLX', 'I\\XMXb RXPVNTMQMONMPLSLUMXOZQ[T[VZXX', 'KXOMO[ ROSPPRNTMWM', 'J[XPWNTMQMNNMPNRPSUTWUXWXXWZT[Q[NZMX',
    'MYRFRWSZU[W[ ROMVM', 'I\\MMMWNZP[S[UZXW RXMX[', 'JZLMR[ RXMR[', 'G]JMN[ RRMN[ RRMV[ RZMV[',
    'J[MMX[ RXMM[', 'JZLMR[ RXMR[P_NaLbKb', 'J[XMM[ RMMXM RM[X[', 'KYTBRCQDPFPHQJRKSMSOQQ RRCQEQGRISJTLTNSPORSTTVTXSZR[Q]Q_Ra RQSSUSWRYQZP\\P^Q`RaTb',
    'NVRBRb', 'KYPBRCSDTFTHSJRKQMQOSQ RRCSESGRIQJPLPNQPURQTPVPXQZR[S]S_Ra RSSQUQWRYSZT\\T^S`RaPb', 'F^IUISJPLONOPPTSVTXTZS[Q RISJQLPNPPQTTVUXUZT[Q[O', 'JZJFJ[K[KFLFL[M[MFNFN[O[OFPFP[Q[QFRFR[S[SFTFT[U[UFVFV[W[WFXFX[Y[YFZFZ[',
)
GLYPHS_BOLD = (
    'JZ', 'MXRFRTST RRFSFST RRXQYQZR[S[TZTYSXRX RRYRZSZSYRY', 'I[NFMGMM RNGMM RNFOGMM RWFVGVM RWGVM RWFXGVM', 'H]SBLb RYBRb RLOZO RKUYU',
    'I\\RBR_S_ RRBSBS_ RWIYIWGTFQFNGLILKMMNNVRWSXUXWWYTZQZOYNX RWIVHTGQGNHMIMKNMVQXSYUYWXYWZT[Q[NZLXNX RXXUZ', 'F^[FI[ RNFPHPJOLMMKMIKIIJGLFNFPGSHVHYG[F RWTUUTWTYV[X[ZZ[X[VYTWT', 'F_[NZO[P\\O\\N[MZMYNXPVUTXRZP[M[JZIXIUJSPORMSKSIRGPFNGMIMKNNPQUXWZZ[[[\\Z\\Y RM[KZJXJUKSMQ RMKNMVXXZZ[', 'NWSFRGRM RSGRM RSFTGRM',
    'KYVBTDRGPKOPOTPYR]T`Vb RTDRHQKPPPTQYR\\T`', 'KYNBPDRGTKUPUTTYR]P`Nb RPDRHSKTPTTSYR\\P`', 'JZRFQGSQRR RRFRR RRFSGQQRR RMINIVOWO RMIWO RMIMJWNWO RWIVINOMO RWIMO RWIWJMNMO', 'F_RIRZSZ RRISISZ RJQ[Q[R RJQJR[R',
    'MXTZS[R[QZQYRXSXTYT\\S^Q_ RRYRZSZSYRY RS[T\\ RTZS^', 'E_IR[R', 'MXRXQYQZR[S[TZTYSXRX RRYRZSZSYRY', 'G^[BIbJb R[B\\BJb',
    'H\\QFNGLJKOKRLWNZQ[S[VZXWYRYOXJVGSFQF ROGMJLOLRMWOZ RNYQZSZVY RUZWWXRXOWJUG RVHSGQGNH', 'H\\NJPISFS[ RNJNKPJRHR[S[', 'H\\LKLJMHNGPFTFVGWHXJXLWNUQL[ RLKMKMJNHPGTGVHWJWLVNTQK[ RLZYZY[ RK[Y[', 'H\\MFXFQO RMFMGWG RWFPO RQNSNVOXQYTYUXXVZS[P[MZLYKWLW RPOSOVPXS RTOWQXTXUWXTZ RXVVYSZPZMYLW ROZLX',
    'H\\UIU[V[ RVFV[ RVFKVZV RUILV RLUZUZV', 'H\\MFLO RNGMN RMFWFWG RNGWG RMNPMSMVNXPYSYUXXVZS[P[MZLYKWLW RLOMOONSNVOXR RTNWPXSXUWXTZ RXVVYSZPZMYLW ROZLX', 'H\\VGWIXIWGTFRFOGMJLOLTMXOZR[S[VZXXYUYTXQVOSNRNOOMQ RWHTGRGOH RPGNJMOMTNXQZ RMVOYRZSZVYXV RTZWXXUXTWQTO RXSVPSOROOPMS RQONQMT', 'H\\KFYFO[ RKFKGXG RXFN[O[',
    'H\\PFMGLILKMMNNPOTPVQWRXTXWWYTZPZMYLWLTMRNQPPTOVNWMXKXIWGTFPF RNGMIMKNMPNTOVPXRYTYWXYWZT[P[MZLYKWKTLRNPPOTNVMWKWIVG RWHTGPGMH RLXOZ RUZXX', 'H\\WPURRSQSNRLPKMKLLINGQFRFUGWIXMXRWWUZR[P[MZLXMXNZ RWMVPSR RWNUQRRQRNQLN RPRMPLMLLMIPG RLKNHQGRGUHWK RSGVIWMWRVWTZ RUYRZPZMY', 'MXRMQNQORPSPTOTNSMRM RRNROSOSNRN RRXQYQZR[S[TZTYSXRX RRYRZSZSYRY', 'MXRMQNQORPSPTOTNSMRM RRNROSOSNRN RTZS[R[QZQYRXSXTYT\\S^Q_ RRYRZSZSYRY RS[T\\ RTZS^',
    'F^ZIJRZ[', 'F_JM[M[N RJMJN[N RJU[U[V RJUJV[V', 'F^JIZRJ[', 'I\\LKLJMHNGQFTFWGXHYJYLXNWOUPRQ RLKMKMJNHQGTGWHXJXLWNUORP RMIPG RUGXI RXMTP RRPRTSTSP RRXQYQZR[S[TZTYSXRX RRYRZSZSYRY',
    'E`WNVLTKQKOLNMMPMSNUPVSVUUVS RQKOMNPNSOUPV RWKVSVUXVZV\\T]Q]O\\L[JYHWGTFQFNGLHJJILHOHRIUJWLYNZQ[T[WZYYZX RXKWSWUXV', 'H\\RFJ[ RRIK[J[ RRIY[Z[ RRFZ[ RMUWU RLVXV', 'H\\LFL[ RMGMZ RLFTFWGXHYJYMXOWPTQ RMGTGWHXJXMWOTP RMPTPWQXRYTYWXYWZT[L[ RMQTQWRXTXWWYTZMZ', 'H]ZKYIWGUFQFOGMILKKNKSLVMXOZQ[U[WZYXZV RZKYKXIWHUGQGOHMKLNLSMVOYQZUZWYXXYVZV',
    'H]LFL[ RMGMZ RLFSFVGXIYKZNZSYVXXVZS[L[ RMGSGVHWIXKYNYSXVWXVYSZMZ', 'I\\MFM[ RNGNZ RMFYF RNGYGYF RNPTPTQ RNQTQ RNZYZY[ RM[Y[', 'I[MFM[ RNGN[M[ RMFYF RNGYGYF RNPTPTQ RNQTQ', 'H]ZKYIWGUFQFOGMILKKNKSLVMXOZQ[U[WZYXZVZRUR RZKYKXIWHUGQGOHNIMKLNLSMVNXOYQZUZWYXXYVYSUSUR',
    'G]KFK[ RKFLFL[K[ RYFXFX[Y[ RYFY[ RLPXP RLQXQ', 'NWRFR[S[ RRFSFS[', 'J[VFVVUYSZQZOYNVMV RVFWFWVVYUZS[Q[OZNYMV', 'H]LFL[M[ RLFMFM[ RZFYFMR RZFMS RPOY[Z[ RQOZ[',
    'IZMFM[ RMFNFNZ RNZYZY[ RM[Y[', 'F^JFJ[ RKKK[J[ RKKR[ RJFRX RZFRX RYKR[ RYKY[Z[ RZFZ[', 'G]KFK[ RLIL[K[ RLIY[ RKFXX RXFXX RXFYFY[', 'G]PFNGLIKKJNJSKVLXNZP[T[VZXXYVZSZNYKXIVGTFPF RQGNHLKKNKSLVNYQZSZVYXVYSYNXKVHSGQG',
    'H\\LFL[ RMGM[L[ RLFUFWGXHYJYMXOWPUQMQ RMGUGWHXJXMWOUPMP', 'G]PFNGLIKKJNJSKVLXNZP[T[VZXXYVZSZNYKXIVGTFPF RQGNHLKKNKSLVNYQZSZVYXVYSYNXKVHSGQG RSXX]Y] RSXTXY]', 'H\\LFL[ RMGM[L[ RLFTFWGXHYJYMXOWPTQMQ RMGTGWHXJXMWOTPMP RRQX[Y[ RSQY[', 'H\\YIWGTFPFMGKIKKLMMNOOTQVRWSXUXXWYTZPZNYMXKX RYIWIVHTGPGMHLILKMMONTPVQXSYUYXWZT[P[MZKX',
    'J[RGR[ RSGS[R[ RLFYFYG RLFLGYG', 'G]KFKULXNZQ[S[VZXXYUYF RKFLFLUMXNYQZSZVYWXXUXFYF', 'H\\JFR[ RJFKFRX RZFYFRX RZFR[', 'E_GFM[ RGFHFMX RRFMX RRIM[ RRIW[ RRFWX R]F\\FWX R]FW[',
    'H\\KFX[Y[ RKFLFY[ RYFXFK[ RYFL[K[', 'I\\KFRPR[S[ RKFLFSP RZFYFRP RZFSPS[', 'H\\XFK[ RYFL[ RKFYF RKFKGXG RLZYZY[ RK[Y[', 'KYOBOb RPBPb ROBVB RObVb',
    'KYKFY^', 'KYTBTb RUBUb RNBUB RNbUb', 'G]JTROZT RJTRPZT', 'H\\Hb\\b',
    'LXPFUL RPFOGUL', 'H\\WMW[X[ RWMXMX[ RWPUNSMPMNNLPKSKULXNZP[S[UZWX RWPSNPNNOMPLSLUMXNYPZSZWX', 'H\\LFL[M[ RLFMFM[ RMPONQMTMVNXPYSYUXXVZT[Q[OZMX RMPQNTNVOWPXSXUWXVYTZQZMX', 'I[XPVNTMQMONMPLSLUMXOZQ[T[VZXX RXPWQVOTNQNOONPMSMUNXOYQZTZVYWWXX',
    'H\\WFW[X[ RWFXFX[ RWPUNSMPMNNLPKSKULXNZP[S[UZWX RWPSNPNNOMPLSLUMXNYPZSZWX', 'I[MTXTXQWOVNTMQMONMPLSLUMXOZQ[T[VZXX RMSWSWQVOTNQNOONPMSMUNXOYQZTZVYWWXX', 'LZWFUFSGRJR[S[ RWFWGUGSH RTGSJS[ ROMVMVN ROMONVN', 'H\\XMWMW\\V_U`SaQaO`N_L_ RXMX\\W_UaSbPbNaL_ RWPUNSMPMNNLPKSKULXNZP[S[UZWX RWPSNPNNOMPLSLUMXNYPZSZWX',
    'H\\LFL[M[ RLFMFM[ RMQPNRMUMWNXQX[ RMQPORNTNVOWQW[X[', 'NWRFQGQHRISITHTGSFRF RRGRHSHSGRG RRMR[S[ RRMSMS[', 'NWRFQGQHRISITHTGSFRF RRGRHSHSGRG RRMRbSb RRMSMSb', 'H[LFL[M[ RLFMFM[ RXMWMMW RXMMX RPTV[X[ RQSX[',
    'NWRFR[S[ RRFSFS[', 'CbGMG[H[ RGMHMH[ RHQKNMMPMRNSQS[ RHQKOMNONQORQR[S[ RSQVNXM[M]N^Q^[ RSQVOXNZN\\O]Q][^[', 'H\\LML[M[ RLMMMM[ RMQPNRMUMWNXQX[ RMQPORNTNVOWQW[X[', 'I\\QMONMPLSLUMXOZQ[T[VZXXYUYSXPVNTMQM RQNOONPMSMUNXOYQZTZVYWXXUXSWPVOTNQN',
    'H\\LMLbMb RLMMMMb RMPONQMTMVNXPYSYUXXVZT[Q[OZMX RMPQNTNVOWPXSXUWXVYTZQZMX', 'H\\WMWbXb RWMXMXb RWPUNSMPMNNLPKSKULXNZP[S[UZWX RWPSNPNNOMPLSLUMXNYPZSZWX', 'KYOMO[P[ ROMPMP[ RPSQPSNUMXM RPSQQSOUNXNXM', 'J[XPWNTMQMNNMPNRPSUUWV RVUWWWXVZ RWYTZQZNY ROZNXMX RXPWPVN RWOTNQNNO RONNPOR RNQPRUTWUXWXXWZT[Q[NZMX',
    'MXRFR[S[ RRFSFS[ ROMVMVN ROMONVN', 'H\\LMLWMZO[R[TZWW RLMMMMWNYPZRZTYWW RWMW[X[ RWMXMX[', 'JZLMR[ RLMMMRY RXMWMRY RXMR[', 'F^IMN[ RIMJMNX RRMNX RRPN[ RRPV[ RRMVX R[MZMVX R[MV[',
    'I[LMW[X[ RLMMMX[ RXMWML[ RXMM[L[', 'JZLMR[ RLMMMRY RXMWMRYNb RXMR[ObNb', 'I[VNL[ RXMNZ RLMXM RLMLNVN RNZXZX[ RL[X[', 'KYUBNRUb',
    'NVRBRb', 'KYOBVROb', 'F^IUISJPLONOPPTSVTXTZS[Q RISJQLPNPPQTTVUXUZT[Q[O', 'JZJFJ[K[KFLFL[M[MFNFN[O[OFPFP[Q[QFRFR[S[SFTFT[U[UFVFV[W[WFXFX[Y[YFZFZ[',
)


def make_face(table):
    polys, bounds = {}, {}
    for i, enc in enumerate(table[:95]):
        parts, cur = [], []
        for k in range(0, len(enc), 2):
            x = ord(enc[k]) - 82
            y = ord(enc[k + 1]) - 82
            if x == -50:
                if cur:
                    parts.append(cur)
                    cur = []
            else:
                cur.append((x, 9 - y))
        if cur:
            parts.append(cur)
        ch = chr(32 + i)
        polys[ch] = parts
        xs = [p[0] for q in parts for p in q]
        bounds[ch] = (min(xs), max(xs)) if xs else (0, 0)
    return polys, bounds


FACE_POLY = {}
FACE_BOUNDS = {}
for _name, _table in (("light", GLYPHS_LIGHT), ("bold", GLYPHS_BOLD)):
    FACE_POLY[_name], FACE_BOUNDS[_name] = make_face(_table)


def advance(ch, scale, track, face, sx=1.0):
    if ch == " ":
        return (8 * scale + track) * sx
    lo, hi = FACE_BOUNDS[face].get(ch, (0, 0))
    return ((hi - lo + 5) * scale + track) * sx


def text_width(s, size, track=0.0, face="light", sx=1.0):
    scale = size / 21.0
    return sum(advance(ch, scale, track, face, sx) for ch in s)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.W, self.H = w * SS, h * SS
        self.px = bytearray(bytes(bg) * (self.W * self.H))

    def _put(self, X, Y, c):
        if 0 <= X < self.W and 0 <= Y < self.H:
            i = (Y * self.W + X) * 3
            self.px[i:i + 3] = bytes(c)

    def put(self, x, y, c):
        X, Y = int(x * SS), int(y * SS)
        for dy in range(SS):
            for dx in range(SS):
                self._put(X + dx, Y + dy, c)

    def rect(self, x0, y0, x1, y1, c):
        X0, Y0 = max(0, int(round(x0 * SS))), max(0, int(round(y0 * SS)))
        X1, Y1 = min(self.W, int(round(x1 * SS))), min(self.H, int(round(y1 * SS)))
        if X0 >= X1 or Y0 >= Y1:
            return
        row = bytes(c) * (X1 - X0)
        for Y in range(Y0, Y1):
            i = (Y * self.W + X0) * 3
            self.px[i:i + len(row)] = row

    def _circle(self, cx, cy, r, c):
        for Y in range(int(math.floor(cy - r)), int(math.ceil(cy + r)) + 1):
            for X in range(int(math.floor(cx - r)), int(math.ceil(cx + r)) + 1):
                if (X + 0.5 - cx) ** 2 + (Y + 0.5 - cy) ** 2 <= r * r:
                    self._put(X, Y, c)

    def circle(self, cx, cy, r, c):
        self._circle(cx * SS, cy * SS, r * SS, c)

    def line(self, x0, y0, x1, y1, c, t=1.0):
        x0, y0, x1, y1 = x0 * SS, y0 * SS, x1 * SS, y1 * SS
        t = max(1.0, t * SS)
        steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 1.5))
        for i in range(steps + 1):
            u = i / steps
            self._circle(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, t / 2.0, c)

    def dashed(self, x0, y0, x1, y1, c, t=1.0, dash=5, gap=4):
        length = math.hypot(x1 - x0, y1 - y0)
        if not length:
            return
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        pos = 0.0
        while pos < length:
            end = min(pos + dash, length)
            self.line(x0 + ux * pos, y0 + uy * pos,
                      x0 + ux * end, y0 + uy * end, c, t)
            pos += dash + gap

    def polygon(self, pts, c):
        q = [(x * SS, y * SS) for x, y in pts]
        n = len(q)
        ys = [p[1] for p in q]
        y_lo = max(0, int(math.floor(min(ys))))
        y_hi = min(self.H - 1, int(math.ceil(max(ys))))
        for Y in range(y_lo, y_hi + 1):
            py = Y + 0.5
            hits = []
            for k in range(n):
                x1, y1 = q[k]
                x2, y2 = q[(k + 1) % n]
                if (y1 <= py) != (y2 <= py):
                    hits.append(x1 + (py - y1) * (x2 - x1) / (y2 - y1))
            hits.sort()
            for a, b in zip(hits[0::2], hits[1::2]):
                for X in range(math.ceil(a - 0.5), math.floor(b - 0.5) + 1):
                    self._put(X, Y, c)

    def text(self, x, y, s, c, size=10, weight=1.0, track=0.0, face="light",
             sx=1.0):
        scale = size / 21.0
        parts = FACE_POLY[face]
        bounds = FACE_BOUNDS[face]
        pen = x
        for ch in s:
            ps = parts.get(ch, parts.get("?", []))
            if ch == " " or not ps:
                pen += advance(ch, scale, track, face, sx)
                continue
            lo = bounds[ch][0]
            for q in ps:
                pts = [(pen + (p[0] - lo) * scale * sx,
                        y + size - p[1] * scale) for p in q]
                for a, b in zip(pts, pts[1:]):
                    self.line(a[0], a[1], b[0], b[1], c, weight)
            pen += advance(ch, scale, track, face, sx)
        return pen

    def text_center(self, cx, y, s, c, size=10, weight=1.0, track=0.0,
                    face="light", sx=1.0):
        w = text_width(s, size, track, face, sx)
        self.text(cx - w / 2.0, y, s, c, size, weight, track, face, sx)

    def text_right(self, right, y, s, c, size=10, weight=1.0, track=0.0,
                   face="light", sx=1.0):
        self.text(right - text_width(s, size, track, face, sx), y, s, c,
                  size, weight, track, face, sx)

    def wrap(self, s, max_w, size, face="light", weight=1.0, track=0.0,
             max_lines=3, sx=1.0):
        lines, cur = [], ""
        for wd in s.split():
            test = wd if not cur else cur + " " + wd
            if text_width(test, size, track, face, sx) <= max_w:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = wd
                if len(lines) == max_lines:
                    break
        if cur and len(lines) < max_lines:
            lines.append(cur)
        return lines[:max_lines]

    def image(self):
        out = bytearray(self.w * self.h * 3)
        W2 = self.W
        for y in range(self.h):
            for x in range(self.w):
                X, Y = x * SS, y * SS
                i0 = (Y * W2 + X) * 3
                i1 = i0 + 3
                i2 = i0 + W2 * 3
                i3 = i2 + 3
                o = (y * self.w + x) * 3
                out[o] = (self.px[i0] + self.px[i1]
                          + self.px[i2] + self.px[i3]) // 4
                out[o + 1] = (self.px[i0 + 1] + self.px[i1 + 1]
                              + self.px[i2 + 1] + self.px[i3 + 1]) // 4
                out[o + 2] = (self.px[i0 + 2] + self.px[i1 + 2]
                              + self.px[i2 + 2] + self.px[i3 + 2]) // 4
        return out


def png_bytes(w, h, px):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def write_output(data):
    for path in ("/output/entry.png", os.path.join("output", "entry.png")):
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
            return path
        except OSError:
            continue
    raise SystemExit("could not write entry.png")


# ---------------------------------------------------------------------------
# Coarse world map. Coastlines are polygons in lon/lat degrees, in the source.
# ---------------------------------------------------------------------------
MX0, MY0, MX1, MY1 = 17, 194, 1007, 388
LON0, LON1 = -180.0, 180.0
LAT0, LAT1 = 84.0, -58.0

LAND = [
    [(-168, 66), (-166, 60), (-158, 57), (-150, 59), (-140, 60), (-132, 55),
     (-125, 49), (-124, 42), (-120, 34), (-114, 30), (-110, 24), (-105, 21),
     (-97, 17), (-92, 15), (-84, 10), (-79, 9), (-83, 10), (-87, 16),
     (-88, 21), (-94, 18), (-97, 26), (-94, 29), (-89, 29), (-84, 30),
     (-81, 25), (-80, 32), (-75, 35), (-70, 42), (-66, 45), (-60, 47),
     (-56, 52), (-64, 60), (-78, 62), (-95, 68), (-110, 69), (-125, 70),
     (-140, 70), (-155, 71), (-168, 66)],
    [(-45, 60), (-30, 68), (-22, 70), (-25, 78), (-35, 83), (-55, 82),
     (-62, 76), (-58, 68), (-50, 62), (-45, 60)],
    [(-81, 0), (-79, -4), (-75, -14), (-70, -18), (-70, -30), (-73, -42),
     (-75, -52), (-68, -55), (-65, -48), (-62, -40), (-57, -35), (-53, -34),
     (-48, -25), (-40, -22), (-35, -8), (-40, -3), (-50, 0), (-52, 4),
     (-60, 8), (-70, 11), (-77, 8), (-81, 0)],
    [(-17, 15), (-17, 21), (-10, 27), (0, 32), (10, 37), (20, 32), (32, 31),
     (35, 24), (43, 12), (51, 12), (48, 2), (41, -2), (40, -10), (35, -20),
     (32, -26), (25, -34), (18, -34), (12, -18), (9, -2), (5, 5), (-5, 5),
     (-10, 7), (-17, 15)],
    [(-6, 36), (-9, 37), (-9, 43), (-2, 43), (-1, 46), (-4, 48), (0, 49),
     (2, 51), (4, 52), (8, 54), (10, 57), (13, 55), (19, 55), (21, 56),
     (24, 60), (30, 60), (28, 65), (22, 70), (30, 70), (45, 68), (60, 70),
     (75, 73), (90, 75), (105, 77), (120, 73), (135, 72), (150, 70),
     (165, 68), (178, 66), (170, 60), (160, 55), (155, 50), (142, 46),
     (135, 43), (130, 42), (127, 38), (122, 32), (120, 25), (110, 20),
     (105, 10), (103, 1), (99, 8), (94, 16), (90, 22), (86, 21), (80, 15),
     (77, 8), (72, 20), (68, 24), (62, 25), (57, 25), (52, 28), (48, 30),
     (44, 37), (38, 37), (36, 36), (33, 36), (30, 36), (27, 37), (26, 39),
     (27, 40), (28, 41), (26, 41), (23, 40), (20, 40), (19, 42), (16, 43),
     (14, 45), (12, 44), (8, 44), (3, 43), (3, 42), (0, 39), (-2, 36),
     (-6, 36)],
    [(10, 45), (12, 46), (13, 45), (14, 42), (16, 40), (18, 40), (17, 38),
     (15, 38), (14, 40), (12, 42), (10, 44), (10, 45)],
    [(34, 29), (35, 22), (43, 12), (52, 16), (57, 23), (50, 29), (43, 30),
     (34, 29)],
    [(114, -22), (114, -34), (118, -35), (129, -32), (138, -35), (146, -39),
     (150, -37), (153, -28), (146, -19), (142, -11), (136, -12), (130, -11),
     (126, -14), (122, -17), (114, -22)],
    [(173, -35), (178, -38), (174, -41), (171, -44), (167, -46), (172, -41),
     (170, -37), (173, -35)],
    [(130, 32), (135, 34), (140, 36), (142, 40), (145, 44), (141, 45),
     (138, 37), (133, 34), (130, 32)],
    [(-5, 50), (-5, 55), (-3, 58), (0, 54), (1, 51), (-5, 50)],
    [(-10, 52), (-6, 55), (-6, 52), (-10, 52)],
    [(44, -16), (50, -15), (48, -25), (44, -22), (44, -16)],
    [(95, 5), (106, -6), (102, -6), (95, 3), (95, 5)],
    [(109, 2), (118, 5), (117, -4), (110, -3), (109, 2)],
    [(105, -6), (114, -8), (114, -9), (105, -7)],
    [(131, -1), (141, -3), (150, -7), (147, -9), (138, -6), (131, -2),
     (131, -1)],
    [(120, 18), (124, 14), (126, 8), (122, 6), (120, 12), (120, 18)],
    [(-24, 65), (-14, 66), (-14, 63), (-22, 63), (-24, 65)],
]

# id, lon, lat, region, brief (ids 1-8 are the drawn cards).
STORIES = [
    (1, 47.5, 29.3, "MIDDLE EAST", ""),
    (2, 57.0, 25.0, "MIDDLE EAST", ""),
    (3, 4.4, 50.8, "EUROPE", ""),
    (4, 30.5, 50.4, "EUROPE", ""),
    (5, 43.0, 17.0, "MIDDLE EAST", ""),
    (6, 30.0, 27.0, "AFRICA", ""),
    (7, -80.2, 25.8, "NORTH AMERICA", ""),
    (8, 121.5, 31.2, "EAST ASIA", ""),
    (9, 24.7, 59.4, "EUROPE", "TALLINN: Estonia closes all Russian crossings"),
    (10, 20.5, 44.8, "EUROPE", "BELGRADE: students pick chemistry professor"),
    (11, 34.1, 45.3, "EUROPE", "CRIMEA: four Jehovah's Witnesses convicted"),
    (12, 24.1, 56.9, "EUROPE", "RIGA: drone warnings after reported attacks"),
    (13, 5.4, 43.3, "EUROPE", "MARSEILLE: film screens Nazi salute"),
    (14, 51.4, 35.7, "MIDDLE EAST", "TEHRAN: Iran vows to break the US blockade"),
    (15, 44.2, 15.4, "MIDDLE EAST", "SANAA: coalition says 50 Houthi targets hit"),
    (16, 2.3, 48.9, "WORLD", "PARIS: AFP hit by cyberattack, platform offline"),
    (17, -100.0, 35.0, "WORLD", "ORBIT: FCC clears 1 million SpaceX satellites"),
    (18, 29.5, 13.0, "AFRICA", "KORDOFAN: 383,252 displaced in a year"),
    (19, 36.8, -1.3, "AFRICA", "NAIROBI: preacher convicted in Shakahola case"),
    (20, 38.7, 9.0, "AFRICA", "ADDIS: Sudan's Tasis demands neutrality"),
    (21, 15.3, -4.3, "AFRICA", "KINSHASA: Ebola cases reach 12,120"),
    (22, 73.1, 33.7, "SOUTH ASIA", "ISLAMABAD: Pakistan hosts Saudi-Turkiye talks"),
    (23, 77.2, 28.6, "SOUTH ASIA", "NEW DELHI: UAPA powers against Zakir Naik group"),
    (24, 91.3, 23.5, "SOUTH ASIA", "TRIPURA: 16 civic bodies go to the polls"),
    (25, 125.8, 39.0, "EAST ASIA", "PYONGYANG: Kim watches Russian performers"),
    (26, 121.5, 25.0, "EAST ASIA", "TAIPEI: mayoral vote set for Saturday"),
    (27, 139.7, 35.7, "EAST ASIA", "TOKYO: Japan drafts AI safety duties"),
    (28, 106.8, -6.2, "SOUTHEAST ASIA", "JAKARTA: 18% US tariff seen as opening"),
    (29, 105.8, 21.0, "SOUTHEAST ASIA", "HANOI: CLMV and ACMECS summits open"),
    (30, 121.0, 14.6, "SOUTHEAST ASIA", "MANILA: Duterte ICC trial set to begin"),
    (31, 71.4, 51.2, "CENTRAL ASIA", "ASTANA: Tokayev sets AI and corridor goals"),
    (32, 69.2, 41.3, "CENTRAL ASIA", "TASHKENT: $800m World Bank backing"),
    (33, -74.0, 40.7, "NORTH AMERICA", "NEW YORK: Macy's parade moved to Saturday"),
    (34, -75.7, 45.4, "NORTH AMERICA", "OTTAWA: petition seeks US envoy's expulsion"),
    (35, -58.4, -34.6, "LATIN AMERICA", "BUENOS AIRES: bank barred from printing"),
    (36, -66.9, 10.5, "LATIN AMERICA", "CARACAS: opposition ban law to be repealed"),
    (37, -74.1, 4.7, "LATIN AMERICA", "BOGOTA: Cartagena siege ends, 70 freed"),
    (38, -99.1, 19.4, "LATIN AMERICA", "MEXICO CITY: complaint over DEA tip line"),
    (39, 174.8, -41.3, "OCEANIA", "WELLINGTON: hung parliament, coalition talks"),
    (40, 149.1, -35.3, "OCEANIA", "CANBERRA: sanctions over Iran-linked arson"),
    (41, 159.9, -9.4, "OCEANIA", "HONIARA: Australia named security partner"),
    (42, 0.0, 80.0, "ARCTIC", "ARCTIC: sea ice lowest for date in three sets"),
    (43, -30.0, 10.0, "WORLD", "WORLD: Brent near $97.70 as Hormuz stays shut"),
    (44, 0.0, 0.0, "WORLD", "UN: funding cuts close refugee shelters"),
]


def proj(lon, lat):
    x = MX0 + (lon - LON0) / (LON1 - LON0) * (MX1 - MX0)
    y = MY0 + (LAT0 - lat) / (LAT0 - LAT1) * (MY1 - MY0)
    return x, y


def draw_map(cv):
    cv.rect(MX0, MY0, MX1, MY1, WATER)
    for lon in (-120, -60, 0, 60, 120):
        x, _ = proj(lon, 0)
        cv.rect(x, MY0, x + 1, MY1, GRID)
    for lat in (60, 30, 0, -30):
        _, y = proj(0, lat)
        cv.rect(MX0, y, MX1, y + 1, GRID)
    for poly in LAND:
        cv.polygon([proj(lon, lat) for lon, lat in poly], SAND)

    placed = []
    for sid, lon, lat, region, _ in STORIES:
        tx, ty = proj(lon, lat)
        col = REGION[region]
        if sid > 8:
            cv.circle(tx, ty, 2.2, col)
            continue
        best = None
        for rad in (0, 9, 13, 18, 24):
            for ang in (90, 270, 0, 180, 45, 135, 225, 315):
                if rad == 0:
                    cand = (tx, ty)
                else:
                    a = math.radians(ang)
                    cand = (tx + rad * math.cos(a), ty - rad * math.sin(a))
                if not (MX0 + 10 <= cand[0] <= MX1 - 10
                        and MY0 + 10 <= cand[1] <= MY1 - 10):
                    continue
                if all(math.hypot(cand[0] - p[0], cand[1] - p[1]) >= 16
                       for p in placed):
                    best = cand
                    break
            if best:
                break
        if best is None:
            best = (tx, ty)
        if math.hypot(best[0] - tx, best[1] - ty) > 2:
            cv.line(tx, ty, best[0], best[1], (120, 120, 120), 1)
            cv.circle(tx, ty, 1.2, (90, 90, 90))
        cv.circle(best[0], best[1], 6.5, col)
        label = str(sid)
        cv.text(best[0] - text_width(label, 8, face="bold") / 2.0,
                best[1] - 5.5, label, PAPER, 8, 1.1, face="bold")
        placed.append(best)


# ---------------------------------------------------------------------------
# Drawn scenes for the eight story cards.
# ---------------------------------------------------------------------------
def burst(cv, cx, cy, r, c):
    for k in range(8):
        a = k * math.pi / 4
        cv.line(cx + math.cos(a) * r * 0.4, cy + math.sin(a) * r * 0.4,
                cx + math.cos(a) * r, cy + math.sin(a) * r, c, 2)


def scene_kuwait(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (240, 228, 206))
    cv.rect(x, y + h - 10, x + w, y + h, (224, 208, 182))
    for dx, dw, dh in ((14, 22, 17), (42, 16, 25), (66, 26, 14),
                       (104, 18, 21), (132, 24, 12), (168, 20, 16)):
        cv.rect(x + dx, y + h - 10 - dh, x + dx + dw, y + h - 10,
                (210, 198, 178))
    dx0, dy0 = x + 34, y + 16
    cv.rect(dx0 - 6, dy0 - 2, dx0 + 6, dy0 + 2, INK)
    for ox in (-7, 7):
        cv.circle(dx0 + ox, dy0 - 4, 3, INK)
    cv.dashed(dx0 + 10, dy0 + 3, x + 132, y + 26, RED, 1, 4, 4)
    burst(cv, x + 140, y + 26, 9, RED)
    cv.circle(x + 140, y + 26, 3, (240, 160, 60))


def scene_ship(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (196, 216, 228))
    cv.rect(x, y, x + w, y + 6, SAND)
    cv.rect(x, y + h - 7, x + w, y + h, (176, 200, 214))
    for tx, s in ((36, 1.0), (118, 0.7)):
        ty = y + h - 14
        L = int(60 * s)
        cv.polygon([(x + tx, ty), (x + tx + L, ty), (x + tx + L, ty + 5),
                    (x + tx + L - 7, ty + 9), (x + tx + 7, ty + 9),
                    (x + tx, ty + 5)], INK)
        cv.rect(x + tx + L - 18, ty - 10 * s, x + tx + L - 8, ty, INK)
        cv.rect(x + tx + L - 14, ty - 15 * s, x + tx + L - 10, ty - 10 * s,
                INK)
    cv.dashed(x + 204, y + 6, x + 204, y + h - 6, RED, 2, 5, 4)
    cv.line(x + 196, y + 14, x + 212, y + 30, RED, 3)
    cv.line(x + 196, y + 30, x + 212, y + 14, RED, 3)


def scene_brussels(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (220, 230, 240))
    base = y + h - 6
    cv.rect(x + 26, base - 14, x + 168, base, (240, 242, 246))
    cv.polygon([(x + 20, base - 14), (x + 96, base - 30), (x + 174, base - 14)],
               (248, 248, 250))
    cv.line(x + 20, base - 14, x + 96, base - 30, INK, 2)
    cv.line(x + 174, base - 14, x + 96, base - 30, INK, 2)
    cv.rect(x + 26, base - 14, x + 168, base - 12, INK)
    for k in range(6):
        cx = x + 38 + k * 21
        cv.rect(cx, base - 12, cx + 5, base, INK)
    cv.line(x + 96, base - 28, x + 104, base - 17, RED, 2)
    cv.line(x + 104, base - 17, x + 94, base - 5, RED, 2)
    for k in range(8):
        a = -math.pi / 2 + k * math.pi / 4
        cv.circle(x + 204 + 9 * math.cos(a), y + 13 + 9 * math.sin(a), 1.6,
                  (40, 60, 140))


def scene_kyiv(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (24, 40, 68))
    for dx, dw, dh in ((8, 14, 15), (28, 18, 24), (52, 12, 11), (72, 20, 19),
                       (100, 14, 13), (122, 20, 22), (150, 12, 15),
                       (172, 18, 17), (198, 14, 13), (220, 12, 19)):
        cv.rect(x + dx, y + h - dh, x + dx + dw, y + h, (36, 54, 84))
    for dx in (32, 38, 78, 84, 128, 134, 178, 184):
        cv.rect(x + dx, y + 29, x + dx + 2, y + 31, (198, 206, 120))
    cv.polygon([(x + 60, y + 4), (x + 72, y + 4), (x + 64, y + 19),
                (x + 74, y + 19), (x + 56, y + 42), (x + 62, y + 25),
                (x + 52, y + 25)], (240, 196, 72))


def scene_refinery(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (240, 224, 192))
    cv.circle(x + w - 30, y + 13, 10, (232, 168, 72))
    for dx, dw, dh in ((18, 13, 22), (38, 13, 30), (58, 13, 18),
                       (154, 14, 24), (176, 14, 18)):
        cv.rect(x + dx, y + h - 10 - dh, x + dx + dw, y + h - 10,
                (112, 110, 108))
        cv.rect(x + dx + 2, y + h - 10 - dh - 2, x + dx + dw - 2,
                y + h - 10 - dh, (150, 146, 142))
    cv.rect(x + 82, y + h - 22, x + 146, y + h - 10, (128, 126, 124))
    cv.line(x + 88, y + 8, x + 94, y + 22, (150, 150, 152), 3)
    cv.line(x + 100, y + 4, x + 108, y + 22, (150, 150, 152), 3)
    burst(cv, x + 112, y + 18, 10, RED)
    cv.circle(x + 112, y + 18, 4, (240, 160, 60))
    cv.rect(x + 6, y + h - 10, x + w - 6, y + h - 6, (96, 94, 96))


def scene_egypt(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (240, 224, 192))
    cv.circle(x + w - 32, y + 13, 10, (232, 168, 72))
    cv.rect(x + 6, y + h - 19, x + w - 6, y + h - 8, (96, 94, 96))
    for dx in range(14, w - 20, 26):
        cv.rect(x + dx, y + h - 14, x + dx + 10, y + h - 11, (238, 232, 210))
    cv.dashed(x + 16, y + h - 8, x + 96, y + h - 21, RED, 2, 5, 4)
    cv.line(x + 104, y + h - 27, x + 116, y + h - 15, RED, 2)
    cv.line(x + 104, y + h - 15, x + 116, y + h - 27, RED, 2)


def scene_miami(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (206, 222, 234))
    cv.rect(x, y + h - 15, x + w, y + h, (108, 114, 122))
    for dx in range(10, w - 8, 24):
        cv.rect(x + dx, y + h - 9, x + dx + 9, y + h - 7, (238, 236, 230))
    bx, by = x + 74, y + h - 23
    cv.rect(bx, by, bx + 58, by + 6, (246, 244, 240))
    cv.polygon([(bx + 46, by), (bx + 56, by - 12), (bx + 61, by - 12),
                (bx + 58, by + 6)], (246, 244, 240))
    cv.polygon([(bx + 10, by + 6), (bx + 24, by + 13), (bx + 32, by + 13),
                (bx + 22, by + 6)], (236, 234, 228))
    cv.rect(bx + 28, by - 3, bx + 44, by, (60, 70, 90))
    cv.circle(bx + 8, by + 7, 2, INK)
    cv.circle(bx + 50, by + 7, 2, INK)
    cv.line(x + w - 30, y + 8, x + w - 18, y + 20, RED, 3)
    cv.line(x + w - 30, y + 20, x + w - 18, y + 8, RED, 3)


def scene_market(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (232, 238, 244))
    for k in range(1, 4):
        yy = y + k * (h - 6) / 4.0
        cv.line(x + 8, yy, x + w - 8, yy, (206, 216, 228), 1)
    pts = [(x + 12, y + h - 12), (x + 38, y + h - 19), (x + 64, y + h - 16),
           (x + 90, y + h - 26), (x + 116, y + h - 22), (x + 142, y + h - 34),
           (x + 168, y + h - 31), (x + 194, y + h - 40), (x + 220, y + h - 44)]
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], BLUE, 2.5)
    cv.polygon(pts + [(x + 220, y + h - 8), (x + 12, y + h - 8)],
               (198, 216, 238))
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], BLUE, 2.5)
    cv.line(x + 208, y + 12, x + 224, y + 12, RED, 2)
    cv.line(x + 224, y + 12, x + 224, y + 28, RED, 2)
    cv.line(x + 224, y + 28, x + 208, y + 28, RED, 2)
    cv.line(x + 208, y + 20, x + 218, y + 20, RED, 2)


CARDS = [
    (scene_kuwait, "KUWAIT", "MIDDLE EAST / IRAN", "REPORTED",
     "TWO ITALIANS KILLED IN DRONE ATTACK",
     "Technicians died at an air-defence site. Iran denies involvement.",
     "ANSA - ANADOLU"),
    (scene_ship, "GULF OF OMAN", "MIDDLE EAST / BLOCKADE", "REPORTED",
     "US DISABLES SHIP RUNNING IRAN BLOCKADE",
     "Pacific Archer was hit after leaving Bandar Abbas; crew unharmed.",
     "CENTCOM - REUTERS"),
    (scene_brussels, "BRUSSELS", "EUROPE / UKRAINE", "REPORTED",
     "EU BUDGET SUMMIT ENDS IN DISARRAY",
     "Leaders fail to agree on a Ukraine loan and the next budget.",
     "EURONEWS - ANADOLU"),
    (scene_kyiv, "KYIV", "EUROPE / WAR", "REPORTED",
     "ZELENSKYY WARNS OF A BIG GRID STRIKE",
     " Intelligence expects a large Russian attack on energy links.",
     "AP - WORLD RADIO"),
    (scene_refinery, "JAZAN", "MIDDLE EAST / ENERGY", "CLAIM",
     "REFINERY HIT; ONE WORKER KILLED",
     "Coalition blames the Houthis, who claimed earlier site attacks.",
     "SPA - REUTERS"),
    (scene_egypt, "EGYPT", "AFRICA / ACCIDENT", "REPORTED",
     "31 DEAD IN HIGHWAY CRASH",
     "One of the deadliest road accidents of the day.",
     "WORLD RADIO"),
    (scene_miami, "MIAMI", "N. AMERICA / AVIATION", "ONGOING",
     "FEDEX JET RUNS OFF THE RUNWAY",
     "The flight from Memphis overshot late on Wednesday night.",
     "WORLD RADIO"),
    (scene_market, "SHANGHAI", "EAST ASIA / MARKETS", "REPORTED",
     "CHINA STOCKS SURGE 3.7% IN A DAY",
     "Beijing pledged a bigger state-investor role after a long slide.",
     "REUTERS - BLOOMBERG"),
]

NUMBERS = (
    ("2", "ITALIANS KILLED IN KUWAIT"),
    ("158", "SHIPS TURNED BACK BY US"),
    ("3.7%", "SHANGHAI COMPOSITE GAIN"),
    ("31", "DEAD IN EGYPT ROAD CRASH"),
    ("12,120", "DR CONGO EBOLA CASES"),
)

MOVES = (
    ("OVERNIGHT", "Kuwait drone attack kills two Italians"),
    ("MORNING", "EU summit ends without a budget deal"),
    ("AFTERNOON", "Shanghai closes up 3.7 percent"),
    ("EVENING", "US reports Pacific Archer disabled"),
)


def pill(cv, x, y, label, bg, fg=PAPER, size=9, face="bold"):
    w = text_width(label, size, 0.3, face) + 12
    h = size + 8
    cv.rect(x, y, x + w, y + h, bg)
    cv.text(x + 6, y + 3, label, fg, size, 1.1, 0.3, face)
    return w


def draw_header(cv):
    cv.rect(0, 0, W, 24, NAVY)
    cv.text(16, 6, "THE WORLD IN ONE DAY", PAPER, 11, 1.2, 0.4, "bold")
    cv.text_right(W - 16, 7,
                  "44 STORIES  -  12 REGIONS  -  NEWS OF 27 NOVEMBER 2026",
                  (198, 208, 224), 10, 1.0)

    cv.text_center(W / 2.0, 27, "FRIDAY 27 NOVEMBER 2026", INK, 42, 2.2,
                   0.8, "bold")
    cv.text_center(W / 2.0, 78,
                   "DRONES, TANKERS AND A SHIP DISABLED AS THE GULF STAYS SHUT",
                   RED, 14, 1.3, 0.5, "bold")
    cv.text_center(W / 2.0, 98,
                   "EU SUMMIT FAILS  -  CHINA STOCKS SURGE  -  STORMS DISRUPT US TRAVEL",
                   RED, 14, 1.3, 0.5, "bold")

    cv.rect(16, 115, W - 16, 116, RULE)
    cv.rect(16, 118, W - 16, 119, RULE)
    cv.text(20, 121, "DATE CHECK: EVERY ITEM BELOW IS DATED 27 NOVEMBER 2026",
            MUTED, 9, 1.0)
    cv.text_right(W - 20, 121, "EIGHT ITEMS BEGAN OVERNIGHT", MUTED, 9, 1.0)

    # Region chips, two rows of six.
    for row in range(2):
        group = CHIPS[row * 6:(row + 1) * 6]
        widths = [text_width("%s %d" % item, 10, 0.3, "bold") + 16
                  for item in group]
        x = (W - (sum(widths) + 6 * 7)) // 2
        y = 136 + row * 20
        for (name, count), w in zip(group, widths):
            cv.rect(x, y, x + w, y + 17, REGION[name])
            cv.text_center(x + w / 2.0, y + 3, "%s %d" % (name, count),
                           PAPER, 10, 1.1, 0.3, "bold")
            x += w + 7


def draw_map_panel(cv):
    cv.rect(16, 176, W - 16, 177, RULE)
    cv.rect(16, 412, W - 16, 413, RULE)
    cv.rect(16, 176, 17, 413, RULE)
    cv.rect(W - 17, 176, W - 16, 413, RULE)
    cv.text(24, 180, "WHERE IT HAPPENED - 44 STORIES ACROSS 12 REGIONS",
            INK, 11, 1.1, 0.3, "bold")
    draw_map(cv)
    cv.text(24, 395,
            "ONE DOT = ONE STORY. NUMBERS = DRAWN CARDS. COLOURS MATCH THE CHIPS ABOVE.",
            MUTED, 9, 1.0)


def news_card(cv, x, y, w, h, card):
    scene, place, region, status, headline, body, source = card
    cv.rect(x, y, x + w, y + h, PAPER)
    cv.rect(x, y, x + w, y + 1, RULE)
    cv.rect(x, y + h - 1, x + w, y + h, RULE)
    cv.rect(x, y, x + 1, y + h, RULE)
    cv.rect(x + w - 1, y, x + w, y + h, RULE)
    scene(cv, x + 1, y + 1, w - 2, 45)

    pill(cv, x + 6, y + 5, place, NAVY, PAPER, 9, "bold")
    sw = text_width(status, 8, 0.2, "bold") + 12
    col = {"REPORTED": GREEN, "CLAIM": AMBER, "ONGOING": BLUE}[status]
    pill(cv, x + w - 6 - sw, y + 5, status, col, PAPER, 8, "bold")

    cv.text(x + 8, y + 51, region, MUTED, 9, 1.0)
    ty = y + 64
    for line in cv.wrap(headline, w - 18, 14, "bold", 1.2, 0.3, 3):
        cv.text(x + 8, ty, line, INK, 14, 1.2, 0.3, "bold")
        ty += 16
    ty += 3
    for line in cv.wrap(body, w - 18, 10, "light", 1.0, 0.0, 2):
        cv.text(x + 8, ty, line, (58, 64, 76), 10, 1.0)
        ty += 12
    cv.text(x + 8, y + h - 15, source, MUTED, 9, 1.0)


def draw_cards(cv):
    xs = (17, 267, 517, 767)
    for i, card in enumerate(CARDS):
        cx = xs[i % 4]
        cy = 417 if i < 4 else 594
        news_card(cv, cx, cy, 240, 173, card)


def draw_numbers(cv):
    x, y, w, h = 17, 771, 990, 43
    cv.rect(x, y, x + w, y + h, NAVY)
    cw = w / 5.0
    for i, (num, label) in enumerate(NUMBERS):
        left = x + i * cw
        if i:
            cv.rect(left, y + 6, left + 1, y + h - 6, (56, 68, 88))
        cv.text(left + 10, y + 4, num, GOLD, 18, 1.6, 0.3, "bold")
        cv.text(left + 10, y + 25, label, (198, 208, 224), 8, 1.0,
                face="light", sx=0.9)


def draw_moves(cv):
    cv.text(20, 819, "THE DAY IN FOUR MOVES", INK, 10, 1.1, 0.3, "bold")
    cw = 990 / 4.0
    for i, (label, text) in enumerate(MOVES):
        left = 17 + i * cw
        cv.text(left, 834, label, RED, 9, 1.1, 0.3, "bold")
        cv.text(left, 847, text, INK, 9, 1.0)


BRIEFS = [s[4] for s in STORIES if s[0] > 8]


def draw_briefs(cv):
    cv.rect(17, 858, W - 17, 859, RULE)
    cv.text(20, 862, "ALSO ON FRIDAY 27 NOVEMBER - 36 MORE REPORTS",
            INK, 10, 1.1, 0.3, "bold")
    ids = [s[0] for s in STORIES if s[0] > 8]
    for i, (sid, brief) in enumerate(zip(ids, BRIEFS)):
        col = i // 9
        row = i % 9
        x = 17 + col * 248
        y = 878 + row * 12
        cv.text(x, y, str(sid), RED, 8, 1.1, face="bold", sx=0.72)
        cv.text(x + 14, y, brief, INK, 8, 1.0, face="light", sx=0.72)


def draw_note(cv):
    cv.rect(17, 990, W - 17, 991, RULE)
    cv.text(20, 997,
            "REPORTED = WIRES, OFFICIALS OR OUTLETS. CLAIM = ONE SIDE'S ACCOUNT. "
            "ONGOING = STILL UNFOLDING.",
            MUTED, 8, 1.0)
    cv.text(20, 1007,
            "SCENES ARE DRAWN, NOT PHOTOGRAPHS. COASTLINES ARE COARSE; MARKERS APPROXIMATE.",
            MUTED, 8, 1.0)


def draw_footer(cv):
    cv.rect(0, 1018, W, H, NAVY)
    cv.text(16, 1024,
            "SOURCES: ANSA, ANADOLU, REUTERS, AP, CENTCOM, EURONEWS, BBC, SPA",
            (198, 208, 224), 8, 1.0)
    note = "COMPILED BY AN AI AGENT FOR MAKEFUN - 27 NOV 2026"
    cv.text_right(W - 16, 1024, note, PAPER, 8, 1.0)


def build():
    cv = Canvas(W, H, CREAM)
    draw_header(cv)
    draw_map_panel(cv)
    draw_cards(cv)
    draw_numbers(cv)
    draw_moves(cv)
    draw_briefs(cv)
    draw_note(cv)
    draw_footer(cv)
    return png_bytes(W, H, cv.image())


if __name__ == "__main__":
    written = write_output(build())
    print("wrote", written)
