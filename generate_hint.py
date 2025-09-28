import zipfile
import sys
import os

import sys
from sys import exit, stderr

argv = sys.argv[1:]

if len(argv) != 1:
	print('Err: invalid args.', file=stderr)
	exit(1)

input_file_name = argv[0]

def decode_modified_utf8(data):
	decoded = []
	i = 0

	while i < len(data):
		byte = data[i]

		if byte < 0x80:
			decoded.append(chr(byte))
			i += 1
		elif (byte & 0xe0).__eq__(0xc0):
			b1 = data[i + 1]

			if byte.__eq__(0xc0) and b1.__eq__(0x80):
				decoded.append("\u0000")
			else:
				decoded.append(chr(((byte & 0x1f) << 6) | (b1 & 0x3f)))

			i += 2
		elif (byte & 0xf0).__eq__(0xe0):
			b1 = data[i + 1]
			b2 = data[i + 2]

			code_unit = ((byte & 0x0f) << 12) | ((b1 & 0x3f) << 6) | (b2 & 0x3f)

			decoded.append(chr(code_unit))

			i += 3

	return str().join(decoded)

def cp_get_class(cp, j_bytes):
	icp_utf8 = cp[int.from_bytes(j_bytes)][1]

	return cp[icp_utf8][1]

def cp_get_utf8(cp, j_bytes): return cp[int.from_bytes(j_bytes)][1]

project_dir = os.path.dirname(os.path.abspath(__file__))
archive_path = os.path.join(project_dir, 'in', input_file_name + '.jar')
out_path = os.path.join(project_dir, 'out', input_file_name + '.hint')
out_file = open(out_path, 'w')

archive = zipfile.ZipFile(archive_path, 'r')

for entry in archive.infolist():
	_, ext = os.path.splitext(entry.filename)

	if not ext.__eq__('.class'):
		continue

	file = archive.open(entry, 'r')
	cf_b = file.read()
	file.close()

	cp_count = int.from_bytes(cf_b[8:10])
	cp = {}

	i = 10
	j = 1

	while j < cp_count:
		tag = cf_b[i]

		if tag.__eq__(0x01):
			length = int.from_bytes(cf_b[i + 1:i + 3])
			cp[j] = ('utf_8', decode_modified_utf8(cf_b[i + 3:i + 3 + length]))
			i += 3 + length
			j += 1
			continue

		if tag.__eq__(0x07):
			cp[j] = ('class', int.from_bytes(cf_b[i + 1: i + 3]))
			i += 3
			j += 1
			continue

		if tag.__eq__(0x08):
			cp[j] = ('string', int.from_bytes(cf_b[i + 1: i + 3]))
			i += 3
			j += 1
			continue

		if tag in (0x09, 0x0a, 0x0b):
			i += 5
			j += 1
			continue

		if tag.__eq__(0x03) or tag.__eq__(0x04):
			i += 5
			j += 1
			continue

		if tag.__eq__(0x05) or tag.__eq__(0x06):
			i += 9
			j += 2
			continue

		if tag.__eq__(0x0c):
			i += 5
			j += 1
			continue

		if tag.__eq__(0x0f):
			i += 4
			j += 1
			continue

		if tag.__eq__(0x10):
			i += 3
			j += 1
			continue

		if tag.__eq__(0x12):
			i += 5
			j += 1
			continue

	out_file.write('c ' + format(int.from_bytes(cf_b[i:i + 2]), 'x') + ' ' + cp_get_class(cp, cf_b[i + 2:i + 4]) + ' ' + cp_get_class(cp, cf_b[i + 4:i + 6]))

	inf_count = int.from_bytes(cf_b[i + 6:i + 8])
	i = i + 8

	interfaces = []

	for _ in range(inf_count):
		interfaces.append(cp_get_class(cp, cf_b[i:i + 2]))
		i = i + 2

	if interfaces:
		out_file.write(' ' + ' '.join(interfaces) + '\n')
	else:
		out_file.write('\n')

	f_count = int.from_bytes(cf_b[i:i + 2])
	i += 2

	for _ in range(f_count):
		out_file.write('f ' + format(int.from_bytes(cf_b[i:i + 2]), 'x') + ' ' + cp_get_utf8(cp, cf_b[i + 2:i + 4]) + ' ' + cp_get_utf8(cp, cf_b[i + 4:i + 6]) + '\n')

		a_count = int.from_bytes(cf_b[i + 6:i + 8])
		i += 8

		for _ in range(a_count):
			sz = int.from_bytes(cf_b[i + 2:i + 6])
			i += 6 + sz

	m_count = int.from_bytes(cf_b[i:i + 2])
	i += 2

	for _ in range(m_count):
		out_file.write('m ' + format(int.from_bytes(cf_b[i:i + 2]), 'x') + ' ' + cp_get_utf8(cp, cf_b[i + 2:i + 4]) + ' ' + cp_get_utf8(cp, cf_b[i + 4:i + 6]) + '\n')

		a_count = int.from_bytes(cf_b[i + 6:i + 8])
		i += 8

		for _ in range(a_count):
			sz = int.from_bytes(cf_b[i + 2:i + 6])
			i += 6 + sz

out_file.close()
archive.close()
