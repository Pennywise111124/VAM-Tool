package ai.basic.x1.usecase.vam;

import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.stream.Collectors;
import java.util.stream.LongStream;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class VamSampleUseCaseTest {

    @Test
    void drawsExactlyTheShare() {
        var ids = LongStream.rangeClosed(1, 20).boxed().collect(Collectors.toList());
        var seen = new HashSet<Long>();
        for (int seed = 0; seed < 100; seed++) {
            var picked = VamSampleUseCase.pick(ids, 50, new Random(seed));
            assertEquals(10, picked.size());
            assertTrue(ids.containsAll(picked));
            seen.addAll(picked);
        }
        assertEquals(20, seen.size());
    }

    @Test
    void sendsAtLeastOneTask() {
        assertEquals(1, VamSampleUseCase.pick(List.of(1L, 2L, 3L), 1, new Random(1)).size());
        assertEquals(2, VamSampleUseCase.pick(List.of(1L, 2L, 3L), 50, new Random(1)).size());
    }
}
