import sys
pairs = [(b'E:\\Git', b'D:\\Git'), (b'E:\\.git-credentials', b'D:\\.git-credentials')]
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