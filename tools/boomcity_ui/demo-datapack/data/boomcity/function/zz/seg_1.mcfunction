execute if score #t1 bc matches 22.. run return run function boomcity:zz/end {i:1}
scoreboard players set #live bc 1
execute store result storage boomcity:pop p1.t int 1 run scoreboard players get #t1 bc
function boomcity:zz/text with storage boomcity:pop p1
scoreboard players add #t1 bc 1
