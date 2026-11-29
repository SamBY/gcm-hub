import sys
pairs = [(b'E:\\GameCheats', b'D:\\GameCheats'), (b'E:/GameCheats', b'D:/GameCheats')]
for f in sys.argv[1:]:
    data = open(f, 'rb').read()
    new = data
    for a, b in pairs:
        new = new.replace(a, b)
    if new != data:
        open(f, 'wb').write(new)
        print('patched', f)
    else:
        print('unchanged', f)