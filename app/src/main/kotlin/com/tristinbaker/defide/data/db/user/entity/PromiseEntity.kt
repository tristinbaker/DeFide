package com.tristinbaker.defide.data.db.user.entity

import androidx.room.ColumnInfo
import androidx.room.Entity
import androidx.room.PrimaryKey

/** A penance the user promises to offer if a grace is granted. */
@Entity(tableName = "promises")
data class PromiseEntity(
    @PrimaryKey val id: String,
    val grace: String,
    val penance: String,
    @ColumnInfo(name = "created_at") val createdAt: Long,
    @ColumnInfo(name = "grace_received_at") val graceReceivedAt: Long?,
)
