#!/usr/bin/env python3
"""Minimal 8086 + DOS int 21h emulator, just enough to test ITAPATCH.COM.
usage: dosemu_mini.py PROG.COM GAMEDIR [args]   (GAMEDIR = current directory; drive C:, cwd \\GAME)"""
import os, sys, struct

class CPU:
    def __init__(s, prog, cwd, args):
        s.m = bytearray(0x10000)
        s.m[0x100:0x100 + len(prog)] = prog
        a = (' ' + args).encode() if args else b''
        s.m[0x80] = len(a); s.m[0x81:0x81 + len(a)] = a; s.m[0x81 + len(a)] = 13
        s.r = dict(ax=0, bx=0, cx=0, dx=0, si=0, di=0, bp=0, sp=0xFFFE)
        s.ip = 0x100; s.cf = s.zf = s.sf = s.of = 0; s.df = 0
        s.root = os.environ.get('DOSROOT', cwd); s.dcwd = os.environ.get('DOSCWD', ''); s.drive = 2; s.dta = 0x80; s.flist = []; s.handles = {}; s.nexth = 5; s.out = ''; s.done = None
    # registers
    R16 = ['ax', 'cx', 'dx', 'bx', 'sp', 'bp', 'si', 'di']
    def g16(s, i): return s.r[s.R16[i]]
    def s16(s, i, v): s.r[s.R16[i]] = v & 0xFFFF
    def g8(s, i):
        v = s.r[s.R16[i & 3]]; return (v >> 8) & 0xFF if i & 4 else v & 0xFF
    def s8(s, i, v):
        n = s.R16[i & 3]; o = s.r[n]
        s.r[n] = (o & 0xFF) | ((v & 0xFF) << 8) if i & 4 else (o & 0xFF00) | (v & 0xFF)
    def rb(s, a): return s.m[a & 0xFFFF]
    def rw(s, a): return s.m[a & 0xFFFF] | (s.m[(a + 1) & 0xFFFF] << 8)
    def wb(s, a, v): s.m[a & 0xFFFF] = v & 0xFF
    def ww(s, a, v): s.wb(a, v); s.wb(a + 1, v >> 8)
    def fetch(s):
        b = s.m[s.ip]; s.ip = (s.ip + 1) & 0xFFFF; return b
    def fetchw(s):
        w = s.rw(s.ip); s.ip = (s.ip + 2) & 0xFFFF; return w
    def push(s, v): s.r['sp'] = (s.r['sp'] - 2) & 0xFFFF; s.ww(s.r['sp'], v)
    def pop(s):
        v = s.rw(s.r['sp']); s.r['sp'] = (s.r['sp'] + 2) & 0xFFFF; return v
    def modrm(s):
        b = s.fetch(); mod, reg, rm = b >> 6, (b >> 3) & 7, b & 7
        if mod == 3: return reg, ('r', rm)
        if mod == 0 and rm == 6: return reg, ('m', s.fetchw())
        base = [lambda: s.r['bx'] + s.r['si'], lambda: s.r['bx'] + s.r['di'], lambda: s.r['bp'] + s.r['si'],
                lambda: s.r['bp'] + s.r['di'], lambda: s.r['si'], lambda: s.r['di'], lambda: s.r['bp'], lambda: s.r['bx']][rm]()
        if mod == 1: d = s.fetch(); base += d - 256 if d > 127 else d
        elif mod == 2: base += s.fetchw()
        return reg, ('m', base & 0xFFFF)
    def get(s, op, w): return (s.g16(op[1]) if w else s.g8(op[1])) if op[0] == 'r' else (s.rw(op[1]) if w else s.rb(op[1]))
    def put(s, op, v, w):
        if op[0] == 'r': (s.s16 if w else s.s8)(op[1], v)
        else: (s.ww if w else s.wb)(op[1], v)
    def flags(s, res, w):
        mask = 0xFFFF if w else 0xFF; s.zf = int(res & mask == 0); s.sf = int(bool(res & (0x8000 if w else 0x80)))
    def alu(s, op, a, b, w):
        mask = 0xFFFF if w else 0xFF
        if op == 0: r = a + b; s.cf = int(r > mask)
        elif op == 1: r = a | b; s.cf = 0
        elif op == 4: r = a & b; s.cf = 0
        elif op in (5, 7): r = a - b; s.cf = int(a < b)
        elif op == 6: r = a ^ b; s.cf = 0
        else: raise Exception('alu %d' % op)
        s.flags(r, w); return r & mask
    def cond(s, c):
        return [None, None, s.cf, not s.cf, s.zf, not s.zf, s.cf or s.zf, not (s.cf or s.zf),
                s.sf, not s.sf, None, None, None, None, None, None][c]
    def run(s, maxsteps=10**7):
        for _ in range(maxsteps):
            if s.done is not None: return s.done
            s.step()
        raise Exception('too many steps')
    def step(s):
        op = s.fetch(); rep = None
        if op in (0xF3, 0xF2): rep = op; op = s.fetch()
        if op in (0x00, 0x01, 0x02, 0x03, 0x08, 0x09, 0x0A, 0x0B, 0x20, 0x21, 0x22, 0x23, 0x28, 0x29, 0x2A, 0x2B,
                  0x30, 0x31, 0x32, 0x33, 0x38, 0x39, 0x3A, 0x3B):
            w = op & 1; d = op & 2; reg, rm = s.modrm(); a = op >> 3
            regv = s.g16(reg) if w else s.g8(reg); rmv = s.get(rm, w)
            if d: r = s.alu(a, regv, rmv, w); (a != 7) and (s.s16 if w else s.s8)(reg, r)
            else: r = s.alu(a, rmv, regv, w); (a != 7) and s.put(rm, r, w)
        elif op in (0x04, 0x05, 0x0C, 0x0D, 0x24, 0x25, 0x2C, 0x2D, 0x34, 0x35, 0x3C, 0x3D):
            w = op & 1; imm = s.fetchw() if w else s.fetch(); a = op >> 3
            r = s.alu(a, s.r['ax'] if w else s.r['ax'] & 0xFF, imm, w)
            if a != 7: s.s16(0, r) if w else s.s8(0, r)
        elif 0x40 <= op <= 0x4F:
            i = op & 7; v = s.g16(i) + (1 if op < 0x48 else -1); s.flags(v, 1); s.s16(i, v)
        elif 0x50 <= op <= 0x57: s.push(s.g16(op & 7))
        elif 0x58 <= op <= 0x5F: s.s16(op & 7, s.pop())
        elif 0x70 <= op <= 0x7F:
            d = s.fetch(); d = d - 256 if d > 127 else d
            c = s.cond(op & 0xF)
            if c is None: raise Exception('jcc %x' % op)
            if c: s.ip = (s.ip + d) & 0xFFFF
        elif op in (0x80, 0x81, 0x83):
            w = op != 0x80; reg, rm = s.modrm()
            imm = s.fetchw() if op == 0x81 else s.fetch()
            if op == 0x83 and imm > 127: imm = (imm - 256) & 0xFFFF
            r = s.alu(reg, s.get(rm, w), imm, w)
            if reg != 7: s.put(rm, r, w)
        elif op in (0x88, 0x89, 0x8A, 0x8B):
            w = op & 1; reg, rm = s.modrm()
            if op & 2: (s.s16 if w else s.s8)(reg, s.get(rm, w))
            else: s.put(rm, s.g16(reg) if w else s.g8(reg), w)
        elif op == 0xA0: s.s8(0, s.rb(s.fetchw()))
        elif op == 0xA1: s.s16(0, s.rw(s.fetchw()))
        elif op == 0xA2: s.wb(s.fetchw(), s.r['ax'])
        elif op == 0xA3: s.ww(s.fetchw(), s.r['ax'])
        elif 0xB0 <= op <= 0xB7: s.s8(op & 7, s.fetch())
        elif 0xB8 <= op <= 0xBF: s.s16(op & 7, s.fetchw())
        elif op in (0xC6, 0xC7):
            w = op & 1; reg, rm = s.modrm(); s.put(rm, s.fetchw() if w else s.fetch(), w)
        elif op in (0xFE, 0xFF):
            w = op & 1; reg, rm = s.modrm()
            if reg in (0, 1): v = s.get(rm, w) + (1 if reg == 0 else -1); s.flags(v, w); s.put(rm, v, w)
            else: raise Exception('FF /%d' % reg)
        elif op in (0xF6, 0xF7):
            w = op & 1; reg, rm = s.modrm()
            if reg != 0: raise Exception('F7 /%d' % reg)
            imm = s.fetchw() if w else s.fetch(); s.cf = 0; s.flags(s.get(rm, w) & imm, w)
        elif op in (0x84, 0x85):
            w = op & 1; reg, rm = s.modrm(); s.cf = 0; s.flags(s.get(rm, w) & (s.g16(reg) if w else s.g8(reg)), w)
        elif op == 0xE8: d = s.fetchw(); s.push(s.ip); s.ip = (s.ip + d) & 0xFFFF
        elif op == 0xC3: s.ip = s.pop()
        elif op == 0xE9: d = s.fetchw(); s.ip = (s.ip + d) & 0xFFFF
        elif op == 0xEB: d = s.fetch(); s.ip = (s.ip + (d - 256 if d > 127 else d)) & 0xFFFF
        elif op == 0xF8: s.cf = 0
        elif op == 0xF9: s.cf = 1
        elif op == 0xFC: s.df = 0
        elif op == 0xAC: s.s8(0, s.rb(s.r['si'])); s.r['si'] = (s.r['si'] + 1) & 0xFFFF
        elif op == 0xAD: s.s16(0, s.rw(s.r['si'])); s.r['si'] = (s.r['si'] + 2) & 0xFFFF
        elif op == 0xAA: s.wb(s.r['di'], s.r['ax']); s.r['di'] = (s.r['di'] + 1) & 0xFFFF
        elif op == 0xAB: s.ww(s.r['di'], s.r['ax']); s.r['di'] = (s.r['di'] + 2) & 0xFFFF
        elif op == 0xA6:
            def one():
                s.alu(7, s.rb(s.r['si']), s.rb(s.r['di']), 0)
                s.r['si'] = (s.r['si'] + 1) & 0xFFFF; s.r['di'] = (s.r['di'] + 1) & 0xFFFF
            if rep is None: one()
            else:
                while s.r['cx']:
                    one(); s.r['cx'] -= 1
                    if (rep == 0xF3 and not s.zf) or (rep == 0xF2 and s.zf): break
        elif op == 0xCD: s.int21(s.fetch())
        else: raise Exception('opcode %02x at %04x' % (op, (s.ip - 1) & 0xFFFF))
    # ---- DOS ----
    def cstr(s, a):
        e = s.m.index(0, a); return s.m[a:e].decode('latin1')
    def dospath(s, name):
        if len(name) > 1 and name[1] == ':':
            if name[0].upper() != 'C': return None
            name = name[2:]
        if not name.startswith('\\'): name = '\\'.join(x for x in (s.dcwd, name) if x)
        parts = []
        for x in name.strip('\\').split('\\'):
            if x in ('', '.'): continue
            if x == '..': parts and parts.pop(); continue
            parts.append(x)
        return parts
    def path(s, name):
        parts = s.dospath(name)
        if parts is None: return None
        d = s.root
        for i, p in enumerate(parts):
            hit = [x for x in os.listdir(d) if x.lower() == p.lower()] if os.path.isdir(d) else []
            if i < len(parts) - 1:
                if not hit: return None
                d = os.path.join(d, hit[0])
            else: return os.path.join(d, hit[0] if hit else p)
        return d
    def ok(s, ax=None):
        s.cf = 0
        if ax is not None: s.r['ax'] = ax & 0xFFFF
    def fail(s, code): s.cf = 1; s.r['ax'] = code
    def int21(s, n):
        assert n == 0x21, n
        ah = s.r['ax'] >> 8; al = s.r['ax'] & 0xFF; dx = s.r['dx']; bx = s.r['bx']; cx = s.r['cx']
        if ah == 9:
            e = s.m.index(ord('$'), dx); t = s.m[dx:e].decode('latin1'); s.out += t; sys.stdout.write(t)
        elif ah == 0x4C: s.done = al
        elif ah == 0x19: s.s8(0, s.drive)
        elif ah == 0x0E: s.drive = 2 if (dx & 0xFF) == 2 else s.drive; s.s8(0, 26)
        elif ah == 0x02: t = chr(dx & 0xFF); s.out += t; sys.stdout.write(t)
        elif ah == 0x47:
            b = s.dcwd.upper().encode(); s.m[s.r['si']:s.r['si'] + len(b) + 1] = b + b'\0'; s.ok(0x0100)
        elif ah == 0x3B:
            parts = s.dospath(s.cstr(dx)); p = s.path(s.cstr(dx))
            if p and os.path.isdir(p): s.dcwd = '\\'.join(parts); s.ok()
            else: s.fail(3)
        elif ah == 0x39:
            p = s.path(s.cstr(dx))
            if p and not os.path.exists(p): os.mkdir(p); s.ok()
            else: s.fail(5)
        elif ah == 0x1A: s.dta = dx
        elif ah in (0x4E, 0x4F):
            if ah == 0x4E:
                pat = s.cstr(dx); dpart = pat.rsplit('\\', 1)[0]; d = s.path(dpart)
                s.flist = sorted(x for x in os.listdir(d) if os.path.isfile(os.path.join(d, x))) if d and os.path.isdir(d) else []
            if not s.flist: return s.fail(18)
            n = s.flist.pop(0).upper().encode()[:12]; a = s.dta + 0x1E
            s.m[a:a + 13] = n + b'\0' * (13 - len(n)); s.ok()
        elif ah == 0x43:
            p = s.path(s.cstr(dx))
            s.ok() if p and os.path.exists(p) else s.fail(2)
        elif ah in (0x3D, 0x3C):
            p = s.path(s.cstr(dx))
            if p is None: return s.fail(3)
            if ah == 0x3D and not os.path.exists(p): return s.fail(2)
            f = open(p, 'r+b' if (ah == 0x3D and al & 3) else ('rb' if ah == 0x3D else 'w+b'))
            h = s.nexth; s.nexth += 1; s.handles[h] = f; s.ok(h)
        elif ah == 0x3E: s.handles.pop(bx).close(); s.ok()
        elif ah == 0x3F:
            d = s.handles[bx].read(cx); s.m[dx:dx + len(d)] = d; s.ok(len(d))
        elif ah == 0x40:
            s.handles[bx].write(bytes(s.m[dx:dx + cx])); s.ok(cx)
        elif ah == 0x42:
            off = (cx << 16) | dx; f = s.handles[bx]; f.seek(off, [0, 1, 2][al]); p = f.tell()
            s.ok(p & 0xFFFF); s.r['dx'] = p >> 16
        else: raise Exception('int21 ah=%02x' % ah)

if __name__ == '__main__':
    c = CPU(open(sys.argv[1], 'rb').read(), sys.argv[2], ' '.join(sys.argv[3:]))
    rc = c.run(); print('[exit %d]' % rc)
