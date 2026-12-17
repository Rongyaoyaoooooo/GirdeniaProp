.text
// The staged AArch64 library carries digital shake in bit 33 and motion in bit 32.
.global padIntent, sensorTest, sensorMerge, keyboard, touch, publish, channelA, channelB, shake
padIntent:
 orr x28,x22,x23,lsl #1
 b retPad
sensorTest:
 csinc w8,wzr,wzr,hs
 b retSensor
sensorMerge:
 orr x28,x28,x8
 b retMerge
keyboard:
 mov w8,w21
 ubfx x10,x21,#32,#1
 orr x8,x8,x10,lsl #33
 orr x28,x8,x28
 b retKeyboard
touch:
 and x8,x21,#0x1ffffffff
 orr x28,x8,x28
 b retTouch
publish:
 str w9,[x19]
 ldr w10,[sp,#0x18]
 adrp x11,digital
 add x11,x11,:lo12:digital
 ubfx x12,x9,#33,#1
 strb w12,[x11,x10]
 b retPublish
channelA:
 mov w15,w8
 add w8,w19,w8,lsl #2
 b retA
channelB:
 mov w15,w8
 add w8,w19,w8,lsl #2
 b retB
shake:
 add w8,w26,#0x38
 lsr w16,w15,#2
 cbnz w16,normal
 adrp x16,digital
 add x16,x16,:lo12:digital
 ldrb w17,[x16,w15,uxtw]
 cbz w17,normal
 // Same success stores as 800B6378, after game overrides and cooldown.
 add w25,w26,#0x90
 mov w12,#0xcc000000
 b success
normal:
 b retShake
// Recover phase faster following scene loads and missed vblanks.
// Limit the change per frame to half a millisecond.
.global recover
recover:
 mov x9,#-5
 sdiv x9,x8,x9
 mov w10,#0xa120
 movk w10,#7,lsl #16
 cmp x9,x10
 csel x9,x9,x10,lt
 neg x10,x10
 cmp x9,x10
 csel x8,x9,x10,gt
 b retPll
