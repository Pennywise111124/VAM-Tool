package ai.basic.x1.usecase.vam;

import ai.basic.x1.adapter.port.minio.MinioProp;
import ai.basic.x1.adapter.port.minio.MinioService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.SimpleTransactionStatus;
import org.springframework.transaction.support.TransactionTemplate;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyMap;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class VamUploadCleanupUseCaseTest {

    private final NamedParameterJdbcTemplate jdbc = mock(NamedParameterJdbcTemplate.class);
    private final MinioService minio = mock(MinioService.class);
    private final PlatformTransactionManager transactions = mock(PlatformTransactionManager.class);
    /**
     * For each file, true when its row was put back
     */
    private final List<Boolean> undone = new ArrayList<>();
    private final VamUploadCleanupUseCase cleanup = new VamUploadCleanupUseCase();

    @BeforeEach
    void setUp() {
        var prop = new MinioProp();
        prop.setBucketName("bucket");
        when(transactions.getTransaction(any())).thenAnswer(call -> new SimpleTransactionStatus());
        // The template commits, and the manager turns a commit marked as rollback only into a rollback.
        doAnswer(call -> undone.add(((SimpleTransactionStatus) call.getArgument(0)).isRollbackOnly())).when(transactions).commit(any());
        ReflectionTestUtils.setField(cleanup, "jdbc", jdbc);
        ReflectionTestUtils.setField(cleanup, "minioService", minio);
        ReflectionTestUtils.setField(cleanup, "minioProp", prop);
        ReflectionTestUtils.setField(cleanup, "transaction", new TransactionTemplate(transactions));
        when(jdbc.queryForList(anyString(), anyMap())).thenReturn(List.of(Map.of("id", "1", "object_key", "a"), Map.of("id", "2", "object_key", "b")));
    }

    @Test
    void keepsTheRowOfAFileThatCouldNotBeRemoved() throws Exception {
        when(jdbc.update(anyString(), anyMap())).thenReturn(1);
        doThrow(new IllegalStateException("storage is down")).when(minio).removeObject("bucket", "a");
        assertEquals(1, cleanup.removeUnused());
        assertEquals(List.of(true, false), undone);
        verify(minio).removeObject("bucket", "b");
    }

    @Test
    void leavesAFileThatALabelJustTook() throws Exception {
        when(jdbc.update(anyString(), eq(Map.of("i", "1")))).thenReturn(0);
        when(jdbc.update(anyString(), eq(Map.of("i", "2")))).thenReturn(1);
        assertEquals(1, cleanup.removeUnused());
        verify(minio, never()).removeObject("bucket", "a");
    }
}
