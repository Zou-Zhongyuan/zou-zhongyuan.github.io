import java.util.Locale;
import java.util.Map;
import java.util.TreeMap;
import org.joda.time.DateTimeUtils;
import org.joda.time.tz.DefaultNameProvider;

public final class JodaProbe {
    public static void main(String[] args) {
        String[][] zones = DateTimeUtils.getDateFormatSymbols(Locale.ENGLISH).getZoneStrings();
        Map<Integer, Integer> widths = new TreeMap<Integer, Integer>();
        for (String[] row : zones) {
            widths.put(row.length, widths.getOrDefault(row.length, 0) + 1);
        }
        System.out.println("widths\t" + widths);
        for (String[] row : zones) {
            if ("America/New_York".equals(row[0])) {
                DefaultNameProvider provider = new DefaultNameProvider();
                System.out.println(row[0] + "\t" + row.length + "\t" + row[2] + "\t"
                        + provider.getShortName(Locale.ENGLISH, row[0], row[2]) + "\t"
                        + provider.getShortName(Locale.ENGLISH, row[0], row[2], true));
                return;
            }
        }
        throw new IllegalStateException("New York is missing from the zone table");
    }
}
