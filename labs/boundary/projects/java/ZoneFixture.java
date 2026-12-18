import java.text.DateFormatSymbols;
import java.text.spi.DateFormatSymbolsProvider;
import java.util.Arrays;
import java.util.Locale;

/** A service-provider fixture for two legal zone-name row widths, in a separate JVM. */
public final class ZoneFixture extends DateFormatSymbolsProvider {
    public Locale[] getAvailableLocales() { return new Locale[] {Locale.ENGLISH}; }

    public DateFormatSymbols getInstance(Locale locale) {
        int width = Integer.getInteger("fixture.width");
        if (width != 5 && width != 6) throw new IllegalArgumentException("width");
        String[] zone = {"America/New_York", "Eastern Standard Time", "EST",
                         "Eastern Daylight Time", "EDT", "Eastern Time"};
        DateFormatSymbols symbols = new DateFormatSymbols(Locale.US);
        symbols.setZoneStrings(new String[][] {Arrays.copyOf(zone, width)});
        return symbols;
    }
}
