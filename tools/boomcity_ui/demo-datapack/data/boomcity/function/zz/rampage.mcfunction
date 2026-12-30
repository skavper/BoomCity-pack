scoreboard players remove #run bc 1
execute store result score #x bc run random value 0..3
execute if score #x bc matches 0 store result score #x bc run random value 5..60
execute if score #x bc matches 5.. run scoreboard players operation #pend bc += #x bc
