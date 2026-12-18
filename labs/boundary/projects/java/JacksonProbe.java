import com.fasterxml.jackson.databind.introspect.AnnotatedConstructor;
import com.fasterxml.jackson.databind.introspect.AnnotationMap;

public final class JacksonProbe {
    public JacksonProbe(int x, int y) {}

    public static void main(String[] args) throws Exception {
        AnnotationMap[] maps = {new AnnotationMap(), new AnnotationMap()};
        AnnotatedConstructor c = new AnnotatedConstructor(
                JacksonProbe.class.getConstructor(int.class, int.class), new AnnotationMap(), maps);
        int index = Integer.parseInt(args[0]);
        String result;
        try {
            AnnotationMap m = c.getParameterAnnotations(index);
            result = m == null ? "null" : m == maps[1] ? "second-map" : "other-map";
        } catch (ArrayIndexOutOfBoundsException e) {
            result = e.getClass().getName();
        }
        System.out.println(index + "\t" + result);
    }
}
