import subprocess,sys
for n in (1000000,10000000):
    subprocess.run([sys.executable,'generate.py','--rows',str(n)],check=True)
    subprocess.run([sys.executable,'benchmark.py','--out',f'results/{n}'],check=True)
