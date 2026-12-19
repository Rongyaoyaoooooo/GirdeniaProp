.global handheld
// E1 getZoomTargetMin after common, before scripted blending.
// Unused bytes following the four digital flags hold frame, widening and hold time.
// The next word is the E1 player object ID, independent of elapsed frames.
.macro readGuest
 add x1,sp,#56
 bl tryRead
 cbz w0,.Ldone
 ldr w0,[sp,#56]
.endm
handheld:
 stp x20,x21,[sp,#-64]!
 stp x22,x23,[sp,#16]
 stp x24,x30,[sp,#32]
 adrp x20,digital
 add x20,x20,:lo12:digital
 // The opening run has its own framing. Leave its original span alone.
 mov w0,#0xa204
 movk w0,#0x8042,lsl #16
 readGuest
 cmp w0,#2
 b.eq .Lreset
 cmp w0,#4
 b.eq .Lreset
 // PauseManager sets the byte at SDA -0x56a0 until pause-off finishes.
 // Reuse the exact scale without advancing either timer or reading actors.
 ldr w0,[x19,#52]
 mov w8,#0x56a0
 sub w0,w0,w8
 readGuest
 tst w0,#0xff000000
 b.ne .Lscale
 ldr w0,[x19,#0x7c]
 add w0,w0,#0x90,lsl #12
 add w0,w0,#0xfc
 readGuest
 ubfx w0,w0,#8,#8
 cmp w0,#1
 b.eq .Lreset
 cmp w0,#4
 b.eq .Lreset
 ldr w0,[x19,#52]
 mov w8,#21268
 sub w0,w0,w8
 readGuest
 ldr w8,[x20,#4]
 sub w8,w0,w8
 cbz w8,.Lscale
 str w0,[x20,#4]
 // A pause can skip an arbitrary number of camera calls. Only advance once.
 // daPyMng player 0, fBaseID bucket and node layout from 80162d00.
 mov w0,#0x4e10
 movk w0,#0x8035,lsl #16
 readGuest
 cbz w0,.Lreset
 ldr w8,[x20,#16]
 cmp w8,w0
 b.eq .LsamePlayer
 str w0,[x20,#16]
 stp wzr,wzr,[x20,#8]
.LsamePlayer:
 mov w21,w0
 and w8,w0,#7
 mov w0,#0x7a70
 movk w0,#0x8037,lsl #16
 add w0,w0,w8,lsl #3
 readGuest
 mov w22,#128
.Lnode:
 cbz w0,.Lreset
 mov w23,w0
 add w0,w0,#8
 readGuest
 mov w24,w0
 readGuest
 cmp w0,w21
 b.eq .Lfound
 subs w22,w22,#1
 b.eq .Lreset
 add w0,w23,#4
 readGuest
 b .Lnode
.Lfound:
 add w0,w24,#0x1000
 add w0,w0,#0x498
 readGuest
 mov w8,#0x6230
 movk w8,#0x8037,lsl #16
 cmp w0,w8
 b.eq .Lflight
 add w0,w24,#0xc4
 readGuest
 fmov s0,w0
 fabs s0,s0
 // Negative timer counts consecutive fast frames. Positive timer latches
 // the wider view through small speed changes, jumps and brief stops.
 ldr w8,[x20,#12]
 cmp w8,#90
 b.gt .Ldecay
 fmov s1,#2.75
 fcmp s0,s1
 b.lt .Ldecay
 fmov s1,#8.0
 fcmp s0,s1
 b.hi .Ldecay
 cmp w8,#0
 b.gt .Lrun
 sub w8,w8,#1
 cmn w8,#36
 b.gt .Lhold
.Lrun:
 mov w8,#90
 b .Lhold
.Lflight:
 mov w8,#135
 b .Lhold
.Ldecay:
 ldr w8,[x20,#12]
 subs w8,w8,#1
 csel w8,w8,wzr,gt
.Lhold:
 str w8,[x20,#12]
 mov w9,#90
 cmp w8,#90
 mov w10,#36
 csel w9,w9,w10,gt
 cmp w8,#0
 csel w9,w9,wzr,gt
 ldr w8,[x20,#8]
 cmp w8,w9
 b.eq .Lscale
 b.hi .Lclose
 // Sprint opens over 36 frames. Flight still responds immediately.
 cmp w9,#90
 mov w10,#5
 mov w11,#1
 csel w10,w10,w11,eq
 add w8,w8,w10
 cmp w8,w9
 csel w8,w8,w9,lo
 b .Lstore
.Lclose:
 sub w8,w8,#1
.Lstore:
 str w8,[x20,#8]
.Lscale:
 ldr d0,[x19,#0xa0]
 fmov d1,#1.0
 fcmp d0,d1
 b.lt .Ldone
 fmov d1,#1.5
 fcmp d0,d1
 b.gt .Ldone
 // Span = (450 + widening) / 540. Near 1.20x, sprint 1.111x, flight 1x.
 ldr w8,[x20,#8]
 add w8,w8,#450
 ucvtf d1,w8
 mov w8,#540
 ucvtf d2,w8
 fdiv d1,d1,d2
 fmul d0,d0,d1
 fcvt s0,d0
 fcvt d0,s0
 str d0,[x19,#0xa0]
 b .Ldone
.Lreset:
 stp wzr,wzr,[x20,#8]
.Ldone:
 ldp x24,x30,[sp,#32]
 ldp x22,x23,[sp,#16]
 ldp x20,x21,[sp],#64
 ldr w8,[x19,#0x7c]
 b retZoom
