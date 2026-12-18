import com.tagtraum.perf.gcviewer.GCEvent;
import com.tagtraum.perf.gcviewer.GCModel;
import com.tagtraum.perf.gcviewer.math.DoubleData;

public final class GCViewerProbe {
    public static void main(String[] args) {
        int sign = Integer.parseInt(args[0]);
        GCModel model = new GCModel(false);
        for (int time : new int[] {1, 3, 3 + sign}) {
            model.add(new GCEvent(time, 10, 5, 20, 0.01, GCEvent.Type.GC));
        }
        DoubleData intervals = model.getPauseInterval();
        System.out.println(sign + "\t" + intervals.getN() + "\t"
                + intervals.getSum() + "\t" + intervals.average());
    }
}
