// SPDX-License-Identifier: Apache-2.0
// Restore the unsigned source layout before Android applies its own platform certificate.
import java.io.IOException;
import java.time.LocalDateTime;
import java.util.Comparator;
import java.util.TreeMap;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.util.zip.ZipOutputStream;

class RepackIms {
    private static int order(String path) {
        if (path.equals("classes.dex")) return 0;
        if (path.equals("resources.arsc")) return 1;
        if (path.equals("AndroidManifest.xml")) return 2;
        if (path.startsWith("res/drawable/")) return 3;
        if (path.startsWith("res/drawable-mdpi/")) return 4;
        if (path.startsWith("res/drawable-hdpi/")) return 5;
        if (path.startsWith("res/drawable-xhdpi/")) return 6;
        if (path.startsWith("res/")) return 7;
        return -1;
    }

    public static void main(String[] args) throws IOException {
        var paths = new TreeMap<String, byte[]>(Comparator.comparingInt(RepackIms::order)
                .thenComparing(Comparator.naturalOrder()));
        int remaining = 8 << 20;
        try (var in = new ZipInputStream(System.in)) {
            for (ZipEntry e; (e = in.getNextEntry()) != null;) {
                var path = e.getName();
                var bytes = in.readNBytes(remaining + 1);
                remaining -= bytes.length;
                if (remaining < 0) throw new IOException("IMS input too large");
                if (order(path) < 0) continue;
                if (paths.put(path, bytes) != null) throw new IOException("Duplicate entry");
            }
        }
        try (var out = new ZipOutputStream(System.out)) {
            for (var item : paths.entrySet()) {
                var entry = new ZipEntry(item.getKey());
                entry.setTimeLocal(LocalDateTime.of(2023, 11, 15, 23, 7, 56));
                if (!item.getKey().endsWith(".xml")) {
                    var crc = new java.util.zip.CRC32();
                    crc.update(item.getValue());
                    entry.setMethod(ZipEntry.STORED);
                    entry.setSize(item.getValue().length);
                    entry.setCrc(crc.getValue());
                }
                out.putNextEntry(entry);
                out.write(item.getValue());
                out.closeEntry();
            }
        }
    }
}
