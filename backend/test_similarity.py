from matching import similarity

ours = "Dvaro pienas 2.5% 1 l"

print("Lidl:  ", similarity(ours, "Dvaro Pienas, 2.5%, 1 l"))
print("Maxima:", similarity(ours, "Pienas Dvaro 2.5% 1 l"))
print("Rimi:  ", similarity(ours, "DVARO pienas 2.5% 1 l"))
print("Iki:   ", similarity(ours, "dvaro pienas 2.5% 1 l"))
print("3.2%:  ", similarity(ours, "Dvaro pienas 3.2% 1 l"))
print("Kableliu ir lietuviškom raidėm:",
      similarity("Žemaitijos pienas 2.5% 1 l", "zemaitijos pienas 2,5% 1 l"))