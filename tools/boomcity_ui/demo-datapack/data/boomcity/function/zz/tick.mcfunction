execute if score #run bc matches 1.. run function boomcity:zz/rampage
execute if score #gap bc matches 1.. run scoreboard players remove #gap bc 1
execute if score #pend bc matches 1.. if score #gap bc matches 0 run function boomcity:zz/place
scoreboard players set #live bc 0
execute if score #t0 bc matches 0.. run function boomcity:zz/seg_0
execute if score #t1 bc matches 0.. run function boomcity:zz/seg_1
execute if score #t2 bc matches 0.. run function boomcity:zz/seg_2
execute if score #t3 bc matches 0.. run function boomcity:zz/seg_3
execute if score #t4 bc matches 0.. run function boomcity:zz/seg_4
execute if score #t5 bc matches 0.. run function boomcity:zz/seg_5
execute if score #t6 bc matches 0.. run function boomcity:zz/seg_6
execute if score #t7 bc matches 0.. run function boomcity:zz/seg_7
execute if score #t8 bc matches 0.. run function boomcity:zz/seg_8
execute if score #live bc matches 1 run scoreboard players set #shown bc 1
execute if score #live bc matches 1 run function boomcity:zz/draw with storage boomcity:pop seg
execute if score #live bc matches 0 if score #shown bc matches 1 run title @a actionbar ""
execute if score #live bc matches 0 run scoreboard players set #shown bc 0
