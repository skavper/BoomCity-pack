execute if score #t4 bc matches 22.. run return run function boomcity:zz/end {i:4}
scoreboard players set #live bc 1
execute store result storage boomcity:pop p4.t int 1 run scoreboard players get #t4 bc
function boomcity:zz/text with storage boomcity:pop p4
scoreboard players add #t4 bc 1
