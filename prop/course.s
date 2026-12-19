// After beginPad, SysExecute has its E1 CPU context in x19.
// Channel 0 only, before bindings/modal filters. Preserve the compare
// flags and the upper motion bits from the existing input path.
// dSmallScore_c::draw. Message 8 is 1UP (types 16 and 20).
// Suppress only its drawing, never the score actor's state machine.
.global dualLifeText
dualLifeText:
 adrp x8,digital
 add x8,x8,:lo12:digital
 add x8,x8,#104
 ldar w8,[x8]
 cbz w8,2f
 stp x0,x30,[sp,#-32]!
 ldr w0,[x0,#12]
 add w0,w0,#0x1fc
 add x1,sp,#16
 bl tryRead
 mov w9,w0
 ldr w8,[sp,#16]
 ldp x0,x30,[sp],#32
 cbz w9,2f
 bic w8,w8,#4
 cmp w8,#16
 b.ne 2f
 ret
2:
 stp x29,x30,[sp,#-48]!
 b afterLifeText
.global dualHudEmitter
dualHudEmitter:
 adrp x8,digital
 add x8,x8,:lo12:digital
 add x8,x8,#104
 ldar w8,[x8]
 cbnz w8,1f
 b hudEmitter
1:
 ret
.global dualTouch
dualTouch:
 adrp x8,digital
 add x8,x8,:lo12:digital
 // Publish the unmodified remote directions before merging our pulses.
 // Only P1's character picker consumes the physical D-pad here.
 orr x10,x21,x28
 add x9,x8,#108
 and w10,w10,#0x1fff
 stlr w10,[x9]
 add x9,x8,#88
 orr x10,x21,x28
 and w10,w10,#0x1000
 stlr w10,[x9]
 sub x9,x9,#8
 orr x10,x21,x28
 and w10,w10,#15
 stlr w10,[x9]
 add x9,x9,#4
 ldar w10,[x9]
 add x8,x8,#68
 ldar w8,[x8]
 orr x28,x28,x8
 cbz w10,touch
 and x9,x21,#0x1ffffffff
 orr x28,x28,x9
 and x28,x28,#0xfffffffffffffff0
 orr x28,x28,x8
 b retTouch
.global courseSample
courseSample:
 adrp x8,digital
 add x8,x8,:lo12:digital
 add x8,x8,#24
 ldar x9,[x8]
 cbz x9,1f
 str x30,[sp,#-16]!
 mov x1,x19
 ldr w0,[x19,#52]
 blr x9
 ldr x30,[sp],#16
1:
 ldur w8,[x29,#-8]
 b afterCourse
// E1 80a286a0: replace the score award only if we stored an item.
// Keep the stock game's sound, transformation and pickup teardown.
.global reservePickup
reservePickup:
 adrp x8,digital
 add x8,x8,:lo12:digital
 add x8,x8,#96
 ldar x9,[x8]
 cbz x9,1f
 str x0,[sp,#-16]!
 blr x9
 mov w9,w0
 ldr x0,[sp],#16
 cbz w9,1f
 b afterPickup
1:
 bl pickupScore
 b afterPickup
// SDL3 opens an AAudio stream; tune it before SDL starts playback.
.global lowBuffer, faceJump, faceRun, faceExtra, keyboardSigns, queueSample
.global gameUsage
gameUsage:
 adrp x8,digital
 add x8,x8,:lo12:digital
 add x8,x8,#56
 ldar x8,[x8]
 cbz x8,1f
 blr x8
 ldr x0,[sp]
1:
 adrp x22,audioTable
 b afterGameUsage
lowBuffer:
 adrp x8,digital
 add x8,x8,:lo12:digital
 add x8,x8,#32
 ldar x8,[x8]
 cbz x8,1f
 ldr x0,[x19]
 blr x8
1:
 adrp x8,audioTable
 b afterBuffer

// GameCube-style PAD masks. Use menu bindings in the castle and during hint movies.
faceJump:
 adrp x9,digital
 add x9,x9,:lo12:digital
 ldr w9,[x9,#92]
 cmp w9,#1
 b.eq 1f
 and w9,w23,#0x100
 b afterJump
1:
 tst w23,#0x300
 cset w9,ne
 lsl w9,w9,#8
 b afterJump
faceRun:
 adrp x16,digital
 add x16,x16,:lo12:digital
 ldr w16,[x16,#92]
 cmp w16,#1
 b.eq 1f
 tst w23,#0x600
 b afterRun
1:
 tst w23,#0xc00
 b afterRun
faceExtra:
 adrp x11,digital
 add x11,x11,:lo12:digital
 ldr w11,[x11,#92]
 cmp w11,#1
 and w11,w23,#0x800
 csel w11,wzr,w11,eq
 b afterExtra

// Keep the two native BRFNT glyphs. Continue at the D-pad code.
keyboardSigns:
 add x9,sp,#0xf0
 mov x19,xzr
 add x24,x9,#0x10
 add x25,sp,#0x110
 adrp x8,keyDirs
 b afterSigns

// Count queue occupancy before the existing capacity check.
queueSample:
 adrp x10,digital
 add x10,x10,:lo12:digital
 ldp w11,w12,[x10,#44]
 add w11,w11,#1
 add w12,w12,w0
 stp w11,w12,[x10,#44]
 cmp x8,w19,uxtw
 b.ls 1f
 ldr w11,[x10,#52]
 add w11,w11,#1
 str w11,[x10,#52]
1:
 b afterQueue
// Aurora's stage pass has already been fitted to 5:3. The 780 x 456
// foreground copy is screen-aligned. Scaling it a second time shifts
// the slope and pipe covers by 2.63% of their distance from centre.
.global canvasProject
canvasProject:
 cmp w8,#1
 b.ne 1f
 fmov w9,s0
 mov w10,#0xa81
 movk w10,#0x3b28,lsl #16
 sub w9,w9,w10
 add w9,w9,#2
 cmp w9,#4
 b.hi 1f
 fmov w9,s1
 mov w10,#0xb824
 movk w10,#0x3b8f,lsl #16
 sub w9,w9,w10
 add w9,w9,#2
 cmp w9,#4
 b.hi 1f
 fmov s3,#1.0
1:
 fmul s2,s3,s0
 b afterProject
// QueueHasCapacityLocked already holds the AudioBackend mutex.
.global queueReadTuned
queueReadTuned:
 bl queueRead
 tbnz w0,#31,1f
 adrp x8,digital
 add x8,x8,:lo12:digital
 add x8,x8,#72
 ldar x8,[x8]
 cbz x8,1f
 ldr x1,[x20,#0x28]
 ldp w2,w3,[x20,#0x34]
 blr x8
1:
 b afterRead
// E1 boot completion, or a UI state requiring user attention.
.global logoDone, bootNotice, bootWarning
.macro revealGame status
 adrp x8,digital
 add x8,x8,:lo12:digital
 add x8,x8,#64
 mov w9,#\status
 stlr w9,[x8]
.endm
logoDone:
 revealGame 1
 stur xzr,[x0,#12]
 b afterLogo
bootNotice:
 revealGame 2
 stp x29,x30,[sp,#-64]!
 b afterNotice
bootWarning:
 revealGame 2
 stp x29,x30,[sp,#-64]!
 b afterWarning
