package com.tristinbaker.defide.data.db.user.dao

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import com.tristinbaker.defide.data.db.user.entity.PromiseEntity
import kotlinx.coroutines.flow.Flow

@Dao
interface PromiseDao {
    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(promise: PromiseEntity)

    @Query("SELECT * FROM promises ORDER BY created_at ASC")
    fun getAll(): Flow<List<PromiseEntity>>

    @Query("UPDATE promises SET grace_received_at = :receivedAt WHERE id = :id")
    suspend fun markGraceReceived(id: String, receivedAt: Long)

    @Query("DELETE FROM promises WHERE id = :id")
    suspend fun delete(id: String)
}
