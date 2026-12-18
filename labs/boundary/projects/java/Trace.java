import com.sun.jdi.*;
import com.sun.jdi.connect.*;
import com.sun.jdi.event.*;
import com.sun.jdi.request.*;
import java.io.*;
import java.util.*;

/** Launch a local probe VM and record the requested source lines that actually execute. */
public final class Trace {
    public static void main(String[] args) throws Exception {
        LaunchingConnector launcher = Bootstrap.virtualMachineManager().defaultConnector();
        Map<String, Connector.Argument> options = launcher.defaultArguments();
        options.get("options").setValue(args[0]);
        options.get("main").setValue(args[1]);
        VirtualMachine vm = launcher.launch(options);
        Process child = vm.process();
        try {
            ClassPrepareRequest prepare = vm.eventRequestManager().createClassPrepareRequest();
            prepare.addClassFilter(args[2]);
            prepare.enable();
            Set<Integer> lines = new TreeSet<>();
            boolean finished = false;
            while (!finished) {
                EventSet events = vm.eventQueue().remove(15000);
                if (events == null) throw new IOException("Probe timeout");
                for (Event event : events) {
                    if (event instanceof ClassPrepareEvent) {
                        ReferenceType type = ((ClassPrepareEvent) event).referenceType();
                        for (String line : args[3].split(",")) {
                            Location loc = type.locationsOfLine(Integer.parseInt(line)).get(0);
                            BreakpointRequest bp = vm.eventRequestManager().createBreakpointRequest(loc);
                            // GCViewer's two prefix events reach this line once before the tested event.
                            bp.addCountFilter(Integer.parseInt(args[4]));
                            bp.enable();
                        }
                    } else if (event instanceof BreakpointEvent) {
                        lines.add(((BreakpointEvent) event).location().lineNumber());
                    } else if (event instanceof VMDeathEvent || event instanceof VMDisconnectEvent) {
                        finished = true;
                    }
                }
                if (!finished) events.resume();
            }
            try (BufferedReader out = new BufferedReader(new InputStreamReader(child.getInputStream()))) {
                out.lines().forEach(System.out::println);
            }
            if (child.waitFor() != 0) {
                new BufferedReader(new InputStreamReader(child.getErrorStream())).lines().forEach(System.err::println);
                throw new IOException("Probe failed");
            }
            System.out.println(lines);
        } finally {
            child.destroy();
        }
    }
}
