; Symbol table 
; name welcome type Type.STRING location 0x10000000 value "Compute GCD(x, y) using Euclid's algorithm \n"
; name xprompt type Type.STRING location 0x10000004 value "Enter x: "
; name yprompt type Type.STRING location 0x10000008 value "Enter y: "
; name result type Type.STRING location 0x1000000c value "GCD(x, y) = "
; name x type Type.INT location 0x20000000
; name y type Type.INT location 0x20000004
; name mod type Type.INT location 0x20000008
; name tmp type Type.INT location 0x2000000c
; name prompt type Type.STRING location 0x10000010 value "Enter a number: "

.section .text
;Current temp: 
;IR Code: 
LA t0, 268435456
PUTS t0
LA t1, 268435460
PUTS t1
GETI t2
LA t3, 536870912
SW t2, 0(t3)
LA t4, 268435464
PUTS t4
GETI t5
LA t6, 536870916
SW t5, 0(t6)
loop3:
LA t8, 536870912
LW t9, 0(t8)
LI t7, 0
BEQ t9, t7, done3
LA t11, 536870912
LW t12, 0(t11)
LA t13, 536870916
LW t14, 0(t13)
BGT t12, t14, else1
LA t16, 536870912
LW t17, 0(t16)
LA t18, 536870924
SW t17, 0(t18)
LA t19, 536870916
LW t20, 0(t19)
LA t21, 536870912
SW t20, 0(t21)
LA t22, 536870924
LW t23, 0(t22)
LA t24, 536870916
SW t23, 0(t24)
else1:
loop2:
LA t25, 536870912
LW t26, 0(t25)
LA t27, 536870916
LW t28, 0(t27)
BLT t26, t28, done2
LA t30, 536870912
LW t31, 0(t30)
LA t32, 536870916
LW t33, 0(t32)
SUB t34, t31, t33
LA t35, 536870912
SW t34, 0(t35)
J loop2
done2:
LA t36, 536870912
LW t37, 0(t36)
PUTI t37
LA t38, 536870916
LW t39, 0(t38)
PUTI t39
J loop3
done3:
LA t40, 268435468
PUTS t40
LA t41, 536870916
LW t42, 0(t41)
PUTI t42
LI t43, 0
HALT

.section .strings
0x10000000 "Compute GCD(x, y) using Euclid's algorithm \n"
0x10000004 "Enter x: "
0x10000008 "Enter y: "
0x1000000c "GCD(x, y) = "
0x10000010 "Enter a number: "
