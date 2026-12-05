package vn.thang.coinnong.engine;

/** Một nến 1h đã đóng. */
public final class K {
    public final long t;
    public final double o, h, l, c, qv, tb;
    public K(long t, double o, double h, double l, double c, double qv, double tb) {
        this.t = t; this.o = o; this.h = h; this.l = l; this.c = c; this.qv = qv; this.tb = tb;
    }
}
